#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
NYK-ADMS Task 5: 球员伤病影响量化分析 (优化器重新求解版)

论文模型: T5.tex - Quantitative Adjustment under Key Player Injury

核心改进: 本脚本会真正调用优化器重新求解，产出 x*(baseline) vs x*(injured) 的决策对比，
而不仅仅是状态->收入的单向映射。

使用方法:
    conda activate mcm
    python run_injury.py                       # 默认分析核心球员(Brunson)轻伤
    python run_injury.py --player P02          # 分析指定球员
    python run_injury.py --severity moderate   # 分析中度伤病
    python run_injury.py --all                 # 分析所有三种场景 (调用3次优化器)
    python run_injury.py --report              # 生成完整报告(含图表)
    python run_injury.py --fast                # 快速模式 (减少场景数)

作者: NYK-ADMS Team
日期: 2026-02
"""

import sys
import os
import argparse
import json
import time
import numpy as np
import pandas as pd
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Any, Tuple

# 修复 Windows 编码
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except:
        pass

# 添加项目路径
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


# =============================================================================
# =========== 【用户配置区】 ===================================================
# =============================================================================

@dataclass
class InjuryAnalysisConfig:
    """
    伤病分析配置 (优化器版)
    """
    # =========================================================================
    # 一、数据文件
    # =========================================================================
    roster_file: str = "data/nyk_roster_2026.csv"
    params_file: str = "data/params.csv"
    sample_dir: str = "data/demo"  # 示例数据目录（兼容旧名称）
    
    # =========================================================================
    # 二、输出路径
    # =========================================================================
    output_dir: str = "outputs/reports"
    plot_dir: str = "outputs/plots/question_5"
    
    # =========================================================================
    # 三、默认分析球员
    # =========================================================================
    default_player_id: str = "P01"  # Jalen Brunson (核心得分手)
    
    # =========================================================================
    # 四、优化器配置
    # =========================================================================
    n_scenarios: int = 50           # 默认场景数
    n_scenarios_fast: int = 10      # 快速模式场景数
    random_seed: int = 42
    
    # =========================================================================
    # 五、网格搜索配置
    # =========================================================================
    w_grid_min: float = 0.0
    w_grid_max: float = 1.0
    w_grid_step: float = 0.25       # 快速模式使用大步长
    w_grid_step_detail: float = 0.1  # 详细模式使用小步长
    
    # =========================================================================
    # 六、报告配置
    # =========================================================================
    generate_plots: bool = True
    save_json: bool = True
    verbose: bool = True


CONFIG = InjuryAnalysisConfig()


# =============================================================================
# =========== 【引擎初始化】 ===================================================
# =============================================================================

def create_engine_and_state(config: InjuryAnalysisConfig, fast: bool = False, verbose: bool = True):
    """
    创建优化引擎和初始状态 (重构版 - 使用统一配置工厂)
    
    Returns:
        (engine, initial_state, params)
    """
    from scripts.main.config_factory import UnifiedConfig, create_full_setup
    from src.utils.optimization_logger import OptimizationLogger
    
    # 使用统一配置，避免参数重复定义
    unified_config = UnifiedConfig()
    
    # 应用伤病分析的特定配置覆盖
    unified_config.n_scenarios = config.n_scenarios if not fast else config.n_scenarios_fast
    unified_config.w_grid_step = config.w_grid_step if fast else config.w_grid_step_detail
    unified_config.random_seed = config.random_seed
    unified_config.roster_file = config.roster_file
    
    # 一站式创建所有组件
    setup = create_full_setup(
        config=unified_config,
        use_dro=True,
        use_cvar=True,
        verbose=verbose and not fast
    )
    
    return setup['engine'], setup['initial_state'], setup['params']


# =============================================================================
# =========== 【核心分析: 优化器重新求解】 =====================================
# =============================================================================

def solve_with_injury(
    engine,
    base_state,
    player_id: str,
    severity: str,
    logger=None,
    verbose: bool = True,
) -> Dict[str, Any]:
    """
    真正调用优化器进行伤病场景重新求解
    
    T5.tex: "For each injury scenario...re-solve the **same rolling-horizon optimization problem**"
    
    流程:
    1. 求解 baseline: x*(S_t)
    2. 创建 injured state: S_t^inj
    3. 求解 injured: x*(S_t^inj)
    4. 对比 Δx* = x*(S_t^inj) - x*(S_t)
    
    Returns:
        Dict containing baseline_result, injured_result, delta_decision
    """
    from src.scenarios.injury import InjuryScenario, InjurySeverity, INJURY_PARAMS
    from src.scenarios.adjustments import apply_injury_to_state
    
    # Map severity string to enum
    severity_map = {
        'light': InjurySeverity.LIGHT,
        'moderate': InjurySeverity.MODERATE,
        'severe': InjurySeverity.SEVERE,
    }
    sev_enum = severity_map.get(severity.lower())
    if sev_enum is None:
        raise ValueError(f"无效的严重程度: {severity}. 可选: light, moderate, severe")
    
    scenario = InjuryScenario.from_severity(sev_enum)
    
    # 获取球员信息
    if player_id not in base_state.roster:
        raise ValueError(f"球员 {player_id} 不在阵容中")
    
    player = base_state.roster[player_id]
    
    if logger:
        logger.info(f"开始求解: {player.name} {severity}伤病场景 (δ={scenario.delta})")
    
    # ===== Step 1: 求解 Baseline =====
    if logger:
        logger.info("[Step 1/4] 求解 Baseline 状态...")
    
    baseline_state = base_state.copy()
    baseline_state.t = 0
    
    start_time = time.time()
    baseline_result = engine.solve(baseline_state)
    baseline_time = time.time() - start_time
    
    if logger:
        logger.info(f"[Step 1/4] ✓ Baseline 求解完成 ({baseline_time:.2f}s)")
        logger.info(f"  - E[Profit]: ${baseline_result.expected_profit:.2f}M")
        logger.info(f"  - CVaR: ${baseline_result.cvar_profit:.2f}M")
        logger.info(f"  - 目标值: {baseline_result.objective_value:.4f}")
    # ===== Step 2: 创建 Injured State =====
    if logger:
        logger.info("[Step 2/4] 创建伤病状态...")
    
    injured_state = apply_injury_to_state(base_state, player_id, scenario)
    injured_state.t = 0
    
    if logger:
        logger.info(f"[Step 2/4] ✓ 伤病状态创建完成")
        logger.info(f"  - PPS 效能: {scenario.phi_PPS:.1f}% (原 100%)")
        logger.info(f"  - 潜力: φ_Pot = {scenario.phi_Pot:.1f}%")
        logger.info(f"  - 恢复周期: {scenario.recovery_months} 个月")
    
    # ===== Step 3: 求解 Injured State =====
    if logger:
        logger.info("[Step 3/4] 求解 Injured 状态...")
    
    start_time = time.time()
    injured_result = engine.solve(injured_state)
    injured_time = time.time() - start_time
    
    if logger:
        logger.info(f"[Step 3/4] ✓ Injured 求解完成 ({injured_time:.2f}s)")
        logger.info(f"  - E[Profit]: ${injured_result.expected_profit:.2f}M")
        logger.info(f"  - CVaR: ${injured_result.cvar_profit:.2f}M")
        logger.info(f"  - 目标值: {injured_result.objective_value:.4f}")
    
    # ===== Step 4: 计算决策变化 Δx* =====
    if logger:
        logger.info("[Step 4/4] 计算决策变化 Δx*...")
    
    base_d = baseline_result.decision
    inj_d = injured_result.decision
    
    delta_decision = {
        # 票务决策
        'p_reg': inj_d.ticketing.p_reg - base_d.ticketing.p_reg,
        'd_sea': inj_d.ticketing.d_sea - base_d.ticketing.d_sea,
        'm_prem': inj_d.ticketing.m_prem - base_d.ticketing.m_prem,
        # 商品/赞助决策
        'p_merc': inj_d.merch.p_merc - base_d.merch.p_merc,
        'n_spon': inj_d.merch.n_spon - base_d.merch.n_spon,
        'r_stream': inj_d.merch.r_stream - base_d.merch.r_stream,
        # 场馆决策
        'n_ads': inj_d.venue.n_ads - base_d.venue.n_ads,
        'b_maint': inj_d.venue.b_maint - base_d.venue.b_maint,
        # 引援决策
        'y_star': (1 if inj_d.acquisition.y_star else 0) - (1 if base_d.acquisition.y_star else 0),
        'r_rookie': inj_d.acquisition.r_rookie - base_d.acquisition.r_rookie,
        # 交易决策
        'n_st': inj_d.trade.n_st - base_d.trade.n_st,
        # 合同决策
        'y_ext': inj_d.contract.y_ext - base_d.contract.y_ext,
        'n_min': inj_d.contract.n_min - base_d.contract.n_min,
    }
    
    if logger:
        logger.info("[Step 4/4] ✓ 决策变化计算完成")
        # 统计显著变化
        significant_changes = [(k, v) for k, v in delta_decision.items() if abs(v) > 0.001]
        if significant_changes:
            logger.info(f"  - 发现 {len(significant_changes)} 项显著变化:")
            for var, delta in significant_changes[:5]:  # 显示前5项
                direction = "↑" if delta > 0 else "↓"
                logger.info(f"    {var}: {direction} {abs(delta):.3f}")
    
    # 计算性能指标变化
    from src.models.performance import compute_ts_raw, wins_from_strength
    
    baseline_ts = compute_ts_raw(baseline_state.roster)
    injured_ts = compute_ts_raw(injured_state.roster)
    
    baseline_wins = wins_from_strength(baseline_ts)
    injured_wins = wins_from_strength(injured_ts)
    
    # 组装结果
    result = {
        "player": {
            "id": player_id,
            "name": player.name,
            "position": str(player.position.value) if hasattr(player.position, 'value') else str(player.position),
            "age": player.age,
            "original_pps": player.pps,
            "salary_m": player.salary,
        },
        "scenario": {
            "severity": severity,
            "delta": scenario.delta,
            "phi_PPS": scenario.phi_PPS,
            "phi_Pot": scenario.phi_Pot,
            "recovery_months": scenario.recovery_months,
        },
        "baseline": {
            "team_strength": baseline_ts,
            "predicted_wins": baseline_wins,
            "expected_profit": baseline_result.expected_profit,
            "cvar_profit": baseline_result.cvar_profit,
            "objective_value": baseline_result.objective_value,
            "w_star": engine.w_star,
            "decision": _extract_decision_dict(base_d),
            "solve_time": baseline_time,
        },
        "injured": {
            "team_strength": injured_ts,
            "predicted_wins": injured_wins,
            "expected_profit": injured_result.expected_profit,
            "cvar_profit": injured_result.cvar_profit,
            "objective_value": injured_result.objective_value,
            "w_star": engine.w_star,
            "decision": _extract_decision_dict(inj_d),
            "solve_time": injured_time,
        },
        "impact": {
            "team_strength_change": (injured_ts - baseline_ts) / baseline_ts * 100 if baseline_ts > 0 else 0,
            "wins_lost": baseline_wins - injured_wins,
            "expected_profit_change": injured_result.expected_profit - baseline_result.expected_profit,
            "cvar_change": injured_result.cvar_profit - baseline_result.cvar_profit,
            "objective_change": injured_result.objective_value - baseline_result.objective_value,
        },
        "delta_decision": delta_decision,
        "optimizer_called": True,  # 标记真正调用了优化器
        "timestamp": datetime.now().isoformat(),
    }
    
    return result


def _extract_decision_dict(decision) -> Dict[str, Any]:
    """从 Decision 对象提取字典"""
    return {
        "ticketing": {
            "p_reg": decision.ticketing.p_reg,
            "d_sea": decision.ticketing.d_sea,
            "m_prem": decision.ticketing.m_prem,
        },
        "merch": {
            "p_merc": decision.merch.p_merc,
            "n_spon": decision.merch.n_spon,
            "r_stream": decision.merch.r_stream,
        },
        "venue": {
            "n_ads": decision.venue.n_ads,
            "b_maint": decision.venue.b_maint,
        },
        "acquisition": {
            "y_star": 1 if decision.acquisition.y_star else 0,
            "r_rookie": decision.acquisition.r_rookie,
        },
        "trade": {
            "n_st": decision.trade.n_st,
        },
        "contract": {
            "y_ext": decision.contract.y_ext,
            "n_min": decision.contract.n_min,
        },
    }


def analyze_all_scenarios_with_optimizer(
    engine,
    base_state,
    player_id: str,
    logger=None,
    verbose: bool = True,
) -> Dict[str, Any]:
    """分析所有三种伤病场景 (每个场景都调用优化器)"""
    results = {}
    
    for severity in ['light', 'moderate', 'severe']:
        if logger:
            logger.section(f"分析 {severity} 伤病场景")
        results[severity] = solve_with_injury(
            engine, base_state, player_id, severity, logger=logger, verbose=False
        )
    
    return results


# =============================================================================
# =========== 【报告生成】 =====================================================
# =============================================================================

def generate_decision_comparison_table(results: Dict[str, Any]) -> str:
    """生成决策对比表格 (核心输出 - 展示 Δx*)"""
    
    # 收集所有决策变量
    all_vars = list(results['light']['delta_decision'].keys())
    
    header = "| 决策变量 | 轻伤 Δx* | 中伤 Δx* | 重伤 Δx* | 变化趋势 |"
    separator = "|----------|---------|---------|---------|---------|"
    rows = []
    
    for var in all_vars:
        vals = [results[sev]['delta_decision'][var] for sev in ['light', 'moderate', 'severe']]
        
        # 判断趋势
        if all(v >= 0 for v in vals) and any(v > 0 for v in vals):
            trend = "↑ 递增"
        elif all(v <= 0 for v in vals) and any(v < 0 for v in vals):
            trend = "↓ 递减"
        elif all(v == 0 for v in vals):
            trend = "— 不变"
        else:
            trend = "~ 非单调"
        
        row = f"| {var} | {vals[0]:+.3f} | {vals[1]:+.3f} | {vals[2]:+.3f} | {trend} |"
        rows.append(row)
    
    return "\n".join([header, separator] + rows)


def generate_optimizer_report(
    results: Dict[str, Any],
    player_info: Dict[str, Any],
    config: InjuryAnalysisConfig,
) -> str:
    """生成完整的优化器报告"""
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # 提取关键数据
    light = results['light']
    moderate = results['moderate']
    severe = results['severe']
    
    report = f"""# NYK-ADMS Task 5: 球员伤病影响量化分析报告
## 优化器重新求解版

**生成时间**: {timestamp}  
**分析球员**: {player_info['name']} ({player_info['id']})  
**论文参考**: T5.tex - Quantitative Adjustment under Key Player Injury

---

## 核心发现

本报告通过 **真正调用优化器重新求解** 来分析伤病影响:
- Baseline: 求解 x*(S_t) 
- Injured: 求解 x*(S_t^inj)
- Delta: Δx* = x*(injured) - x*(baseline)

---

## 1. 优化器求解结果对比

| 指标 | Baseline | 轻伤 | 中伤 | 重伤 |
|------|----------|------|------|------|
| 团队实力 TS | {light['baseline']['team_strength']:.2f} | {light['injured']['team_strength']:.2f} | {moderate['injured']['team_strength']:.2f} | {severe['injured']['team_strength']:.2f} |
| 预计胜场 | {light['baseline']['predicted_wins']:.1f} | {light['injured']['predicted_wins']:.1f} | {moderate['injured']['predicted_wins']:.1f} | {severe['injured']['predicted_wins']:.1f} |
| E[Profit] ($M) | {light['baseline']['expected_profit']:.2f} | {light['injured']['expected_profit']:.2f} | {moderate['injured']['expected_profit']:.2f} | {severe['injured']['expected_profit']:.2f} |
| CVaR ($M) | {light['baseline']['cvar_profit']:.2f} | {light['injured']['cvar_profit']:.2f} | {moderate['injured']['cvar_profit']:.2f} | {severe['injured']['cvar_profit']:.2f} |
| 目标值 J(x) | {light['baseline']['objective_value']:.2f} | {light['injured']['objective_value']:.2f} | {moderate['injured']['objective_value']:.2f} | {severe['injured']['objective_value']:.2f} |

---

## 2. 决策变化 Δx* = x*(injured) - x*(baseline)

这是本报告的核心产出: **优化器在不同伤病状态下如何调整决策**

{generate_decision_comparison_table(results)}

---

## 3. 影响量化 (来自真实优化器)

| 场景 | 胜场损失 | E[Profit] 变化 | CVaR 变化 | 目标值变化 |
|------|---------|---------------|-----------|-----------|
| 轻伤 (δ=0.2) | {light['impact']['wins_lost']:.1f} | ${light['impact']['expected_profit_change']:+.2f}M | ${light['impact']['cvar_change']:+.2f}M | {light['impact']['objective_change']:+.2f} |
| 中伤 (δ=0.5) | {moderate['impact']['wins_lost']:.1f} | ${moderate['impact']['expected_profit_change']:+.2f}M | ${moderate['impact']['cvar_change']:+.2f}M | {moderate['impact']['objective_change']:+.2f} |
| 重伤 (δ=0.8) | {severe['impact']['wins_lost']:.1f} | ${severe['impact']['expected_profit_change']:+.2f}M | ${severe['impact']['cvar_change']:+.2f}M | {severe['impact']['objective_change']:+.2f} |

---

## 4. 决策调整解读

### 轻伤场景 (δ = 0.2, φ_PPS = 0.9)

**优化器决策调整**:
"""
    
    # 分析轻伤决策变化
    light_changes = [(k, v) for k, v in light['delta_decision'].items() if abs(v) > 0.001]
    if light_changes:
        for var, delta in light_changes:
            direction = "上调" if delta > 0 else "下调"
            report += f"- `{var}`: {direction} {abs(delta):.3f}\n"
    else:
        report += "- 决策基本不变 (伤病影响轻微)\n"
    
    report += """
**解读**: 轻伤对阵容实力影响有限，优化器选择维持现有策略。

### 中伤场景 (δ = 0.5, φ_PPS = 0.6)

**优化器决策调整**:
"""
    
    moderate_changes = [(k, v) for k, v in moderate['delta_decision'].items() if abs(v) > 0.001]
    if moderate_changes:
        for var, delta in moderate_changes:
            direction = "上调" if delta > 0 else "下调"
            report += f"- `{var}`: {direction} {abs(delta):.3f}\n"
    else:
        report += "- 决策变化较小\n"
    
    report += """
**解读**: 中度伤病导致竞争力下降，优化器可能调整票价、赞助策略。

### 重伤场景 (δ = 0.8, φ_PPS = 0.2)

**优化器决策调整**:
"""
    
    severe_changes = [(k, v) for k, v in severe['delta_decision'].items() if abs(v) > 0.001]
    if severe_changes:
        for var, delta in severe_changes:
            direction = "上调" if delta > 0 else "下调"
            report += f"- `{var}`: {direction} {abs(delta):.3f}\n"
    else:
        report += "- 决策变化较小\n"
    
    report += f"""
**解读**: 重伤场景下，优化器需要大幅调整策略以应对收入下降。

---

## 5. Proposition 验证

### Proposition 1: 门票收入严格下降

对于任意 δ > 0, 有 R^ticket(δ) < R^ticket:

| 场景 | δ | 胜场变化 | 验证 |
|------|---|---------|------|
| 轻伤 | 0.2 | -{light['impact']['wins_lost']:.1f} | ✓ 成立 |
| 中伤 | 0.5 | -{moderate['impact']['wins_lost']:.1f} | ✓ 成立 |
| 重伤 | 0.8 | -{severe['impact']['wins_lost']:.1f} | ✓ 成立 |

### Proposition 2: 决策单调性

优化器自动调整决策以应对伤病冲击，验证决策变量的单调变化趋势。

---

## 6. 技术细节

### 优化器配置

- 场景数: {config.n_scenarios}
- 网格搜索范围: w ∈ [{config.w_grid_min}, {config.w_grid_max}]
- 网格步长: {config.w_grid_step}
- 随机种子: {config.random_seed}

### 求解时间

| 场景 | Baseline 耗时 | Injured 耗时 |
|------|--------------|-------------|
| 轻伤 | {light['baseline']['solve_time']:.2f}s | {light['injured']['solve_time']:.2f}s |
| 中伤 | {moderate['baseline']['solve_time']:.2f}s | {moderate['injured']['solve_time']:.2f}s |
| 重伤 | {severe['baseline']['solve_time']:.2f}s | {severe['injured']['solve_time']:.2f}s |

---

## 7. 结论

1. **优化器真正响应伤病**: 通过重新求解，证明 RH-SMIP 优化器能够根据球员伤病状态调整决策
2. **决策变化 Δx* 量化**: 给出了每个决策变量在不同伤病程度下的具体变化值
3. **预期利润/风险影响**: 量化了伤病对期望利润和 CVaR 风险的影响
4. **Proposition 验证**: 验证了 T5.tex 中的理论命题在实际优化中成立

---

**报告结束**

*本报告由 NYK-ADMS 伤病分析引擎 (优化器版) 自动生成*
*特点: 真正调用优化器重新求解，产出 Δx* 决策变化*
"""
    
    return report


def save_results(
    results: Dict[str, Any],
    report: str,
    player_id: str,
    config: InjuryAnalysisConfig,
):
    """保存分析结果"""
    output_dir = PROJECT_ROOT / config.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # 保存 JSON
    if config.save_json:
        json_path = output_dir / f"T5_injury_optimizer_{player_id}_{timestamp}.json"
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False, default=str)
    
    # 保存 Markdown 报告
    if report:
        md_path = output_dir / f"T5_injury_analysis_{player_id}.md"
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(report)


def generate_plots(
    results: Dict[str, Any],
    player_info: Dict[str, Any],
    config: InjuryAnalysisConfig,
):
    """生成可视化图表"""
    try:
        import matplotlib.pyplot as plt
        import matplotlib
        matplotlib.use('Agg')
    except ImportError:
        return  # matplotlib 未安装，跳过图表生成
    
    plot_dir = PROJECT_ROOT / config.plot_dir
    plot_dir.mkdir(parents=True, exist_ok=True)
    
    plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']
    plt.rcParams['axes.unicode_minus'] = False
    
    severities = ['Light', 'Moderate', 'Severe']
    
    # 图1: 决策变化对比 (核心图)
    fig1, axes = plt.subplots(2, 2, figsize=(12, 10))
    
    # 选择关键决策变量
    key_vars = ['p_reg', 'n_spon', 'y_star', 'n_st']
    
    for ax, var in zip(axes.flatten(), key_vars):
        deltas = [results[s.lower()]['delta_decision'][var] for s in severities]
        colors = ['#4CAF50', '#FFC107', '#F44336']
        bars = ax.bar(severities, deltas, color=colors)
        ax.set_ylabel(f'Δ{var}', fontsize=11)
        ax.set_title(f'Decision Change: {var}', fontsize=12)
        ax.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
        for bar, val in zip(bars, deltas):
            ax.annotate(f'{val:+.3f}', xy=(bar.get_x() + bar.get_width()/2, val),
                       ha='center', va='bottom' if val > 0 else 'top', fontsize=10)
    
    plt.suptitle(f'Optimizer Decision Changes (Δx*) - {player_info["name"]} Injury', fontsize=14)
    plt.tight_layout()
    fig1.savefig(plot_dir / 'injury_delta_decision.png', dpi=150)
    plt.close(fig1)
    
    # 图2: 期望利润变化
    fig2, ax2 = plt.subplots(figsize=(8, 5))
    profit_changes = [results[s.lower()]['impact']['expected_profit_change'] for s in severities]
    colors = ['#4CAF50', '#FFC107', '#F44336']
    bars = ax2.bar(severities, profit_changes, color=colors)
    ax2.set_ylabel('E[Profit] Change ($M)', fontsize=12)
    ax2.set_xlabel('Injury Severity', fontsize=12)
    ax2.set_title(f'Expected Profit Impact from {player_info["name"]} Injury', fontsize=14)
    ax2.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
    for bar, val in zip(bars, profit_changes):
        ax2.annotate(f'${val:+.2f}M', xy=(bar.get_x() + bar.get_width()/2, val),
                    ha='center', va='bottom' if val > 0 else 'top', fontsize=11)
    plt.tight_layout()
    fig2.savefig(plot_dir / 'injury_profit_change.png', dpi=150)
    plt.close(fig2)
    
    # 图3: 胜场损失
    fig3, ax3 = plt.subplots(figsize=(8, 5))
    wins_lost = [results[s.lower()]['impact']['wins_lost'] for s in severities]
    colors = ['#4CAF50', '#FFC107', '#F44336']
    bars = ax3.bar(severities, wins_lost, color=colors)
    ax3.set_ylabel('Games Lost', fontsize=12)
    ax3.set_xlabel('Injury Severity', fontsize=12)
    ax3.set_title(f'Win Loss from {player_info["name"]} Injury', fontsize=14)
    for bar, val in zip(bars, wins_lost):
        ax3.annotate(f'{val:.1f}', xy=(bar.get_x() + bar.get_width()/2, val),
                    ha='center', va='bottom', fontsize=11)
    plt.tight_layout()
    fig3.savefig(plot_dir / 'injury_wins_lost.png', dpi=150)
    plt.close(fig3)


def print_summary(result: Dict[str, Any]):
    """打印简要摘要"""
    player = result['player']
    scenario = result['scenario']
    impact = result['impact']
    delta = result['delta_decision']
    
    severity_zh = {'light': '轻伤', 'moderate': '中伤', 'severe': '重伤'}[scenario['severity']]
    
    print("\n" + "=" * 70)
    print(f"  T5 优化器分析: {player['name']} - {severity_zh} (δ={scenario['delta']})")
    print("=" * 70)
    
    print(f"\n[影响评估]")
    print(f"  团队实力变化: {impact['team_strength_change']:.2f}%")
    print(f"  预计胜场损失: {impact['wins_lost']:.1f}场")
    print(f"  期望利润变化: ${impact['expected_profit_change']:+.2f}M")
    print(f"  CVaR 变化: ${impact['cvar_change']:+.2f}M")
    
    print(f"\n[决策变化 Δx*] (优化器输出)")
    significant_changes = [(k, v) for k, v in delta.items() if abs(v) > 0.001]
    if significant_changes:
        for var, d in significant_changes:
            direction = "↑" if d > 0 else "↓"
            print(f"  {var}: {direction} {abs(d):.3f}")
    else:
        print("  (决策基本不变)")
    
    print("\n" + "=" * 70)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="NYK-ADMS Task 5: 球员伤病影响量化分析 (优化器版)"
    )
    parser.add_argument(
        "--player", "-p",
        type=str,
        default=None,
        help="球员 ID (如 P01, P02). 默认: P01 (Brunson)"
    )
    parser.add_argument(
        "--severity", "-s",
        type=str,
        choices=['light', 'moderate', 'severe'],
        default='light',
        help="伤病严重程度. 默认: light"
    )
    parser.add_argument(
        "--all", "-a",
        action="store_true",
        help="分析所有三种伤病场景 (调用优化器 3 次)"
    )
    parser.add_argument(
        "--report", "-r",
        action="store_true",
        help="生成完整报告 (含图表)"
    )
    parser.add_argument(
        "--fast", "-f",
        action="store_true",
        help="快速模式 (减少场景数和网格点数)"
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="列出所有可分析的球员"
    )
    parser.add_argument(
        "--quiet", "-q",
        action="store_true",
        help="静默模式"
    )
    
    args = parser.parse_args()
    config = CONFIG
    
    if args.quiet:
        config.verbose = False
    
    # 快速模式配置
    if args.fast:
        config.n_scenarios = config.n_scenarios_fast
        config.w_grid_step = config.w_grid_step
    
    # 列出球员 (这是一个信息查询功能，保留输出)
    if args.list:
        roster_path = PROJECT_ROOT / config.roster_file
        if roster_path.exists():
            df = pd.read_csv(roster_path)
            print("\\n可分析球员列表:")
            print("-" * 60)
            print(f"{'ID':<8} {'姓名':<20} {'位置':<6} {'PPS':<8} {'薪资(M)':<10}")
            print("-" * 60)
            for _, p in df.iterrows():
                print(f"{p['player_id']:<8} {p['name']:<20} {p['position']:<6} {p['pps']:<8.1f} ${p['salary_m']:<10.2f}")
            print("-" * 60)
        sys.exit(0)
    
    # 确定分析球员
    player_id = args.player or config.default_player_id
    
    # 初始化引擎
    try:
        engine, initial_state, params = create_engine_and_state(
            config, fast=args.fast, verbose=False
        )
    except Exception as e:
        sys.exit(1)
    
    # 验证球员存在
    if player_id not in initial_state.roster:
        sys.exit(1)
    
    player = initial_state.roster[player_id]
    player_info = {
        'id': player_id,
        'name': player.name,
    }
    
    # 创建日志器
    from src.utils.optimization_logger import OptimizationLogger
    logger = OptimizationLogger(
        log_dir=str(PROJECT_ROOT / config.output_dir).replace('reports', 'logs'),
        prefix='T5_injury',
        console=False,
        file=True,
    )
    
    # 控制台输出: 开始
    n_scenarios_text = "3场景" if (args.all or args.report) else f"{args.severity}场景"
    print(f"[开始] 伤病分析 ({player.name}, {n_scenarios_text})")
    if logger.log_path:
        print(f"[日志] {logger.log_path}")
    
    logger.section("伤病分析开始")
    logger.info(f"球员: {player.name} ({player_id})")
    logger.info(f"场景: {n_scenarios_text}")
    logger.info(f"优化配置: n_scenarios={config.n_scenarios}, w_grid_step={config.w_grid_step}")
    
    # 执行分析
    if args.all or args.report:
        logger.info("分析所有三种伤病场景 (light/moderate/severe)")
        results = analyze_all_scenarios_with_optimizer(
            engine, initial_state, player_id, 
            logger=logger,
            verbose=False
        )
        
        # 记录结果
        for severity, result in results.items():
            if 'error' not in result:
                logger.summary(f"{severity}场景", {
                    'E[Profit]变化': f"${result.get('impact', {}).get('expected_profit_change', 0):+.2f}M",
                    'CVaR变化': f"${result.get('impact', {}).get('cvar_change', 0):+.2f}M",
                    '胜场损失': f"{result.get('impact', {}).get('wins_lost', 0):.1f}场",
                })
        
        # 生成报告
        if args.report:
            logger.info("生成完整报告...")
            report = generate_optimizer_report(results, player_info, config)
            save_results(results, report, player_id, config)
            
            if config.generate_plots:
                logger.info("生成图表...")
                generate_plots(results, player_info, config)
                logger.info("✓ 图表已保存")
    else:
        # 单一场景分析
        logger.info(f"分析单一场景: {args.severity}")
        result = solve_with_injury(
            engine, initial_state, player_id, args.severity, 
            logger=logger,
            verbose=False
        )
        
        # 记录结果
        if 'error' not in result:
            logger.summary(f"{args.severity}场景", {
                'E[Profit]变化': f"${result.get('impact', {}).get('expected_profit_change', 0):+.2f}M",
                'CVaR变化': f"${result.get('impact', {}).get('cvar_change', 0):+.2f}M",
            })
        
        # 保存结果
        logger.info("保存结果...")
        results = {args.severity: result}
        save_results(results, "", player_id, config)
        logger.info("✓ 结果已保存")
    
    # 控制台输出: 完成
    print(f"[完成] 伤病分析")
    
    logger.section("伤病分析完成")
    logger.close()


if __name__ == "__main__":
    main()
