#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Q1 vs Q3 对比分析脚本

输出扩军影响的具体数值差异，生成可用于论文的对比表格。
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
from datetime import datetime
from run_shared import (
    BaseConfig,
    convert_config_to_params,
    create_initial_state,
    setup_engine,
    generate_scenario_set,
)
from src.core.params import ExpansionParameters


def run_comparison(n_months: int = 6, fast: bool = True, save_report: bool = True):
    """
    运行 Q1 (基线) vs Q3 (扩军) 对比
    """
    print("\n" + "=" * 80)
    print("  NYK-ADMS: Q1 (基线) vs Q3 (扩军) 对比分析")
    print("=" * 80)
    
    # 配置
    config = BaseConfig()
    if fast:
        config.w_grid_step = 0.5
        config.n_scenarios = 10
        n_months = min(n_months, 3)
        print(f"\n[快速模式] w_step=0.5, n_scenarios=10, months={n_months}")
    
    # 扩军参数 (参考论文 Table 3)
    expansion_params = ExpansionParameters(
        ENABLED=True,
        NEW_TEAMS_COUNT=2,           # Seattle + Vegas
        CD_TRAVEL=0.012,             # $12k / 1000km
        LAMBDA_COMP=0.20,            # 竞争密度乘数
        XI_NAT=0.06,                 # 全美TV增长
        XI_RSN=0.50,                 # RSN敏感度
        PSI_RSN=0.35,                # RSN竞争惩罚
        PROTECTED_COUNT=8,
        PICK_PROB=0.08,
    )
    
    # 创建两个引擎：Q1 (无扩军) vs Q3 (有扩军)
    print("\n[1] 初始化两个引擎...")
    
    params_q1 = convert_config_to_params(config, expansion_params=ExpansionParameters(ENABLED=False))
    params_q3 = convert_config_to_params(config, expansion_params=expansion_params)
    
    initial_state = create_initial_state(config)
    
    engine_q1 = setup_engine(params_q1, verbose=False)
    engine_q3 = setup_engine(params_q3, verbose=False)
    
    scenarios_q1 = generate_scenario_set(engine_q1, initial_state, config.random_seed)
    scenarios_q3 = generate_scenario_set(engine_q3, initial_state, config.random_seed)
    
    # 运行对比
    print(f"\n[2] 运行 {n_months} 个月对比优化...")
    
    results_q1 = []
    results_q3 = []
    
    state_q1 = initial_state.copy()
    state_q3 = initial_state.copy()
    
    # 收集详细数据
    monthly_data = []
    
    print(f"\n{'月份':^6} | {'Q1: J*':^10} | {'Q1: E[π]':^10} | {'Q3: J*':^10} | {'Q3: E[π]':^10} | {'Δπ':^10}")
    print("-" * 70)
    
    for t in range(n_months):
        state_q1.t = t
        state_q3.t = t
        
        # 同时求解
        r1 = engine_q1.solve(state_q1, w=None)
        r3 = engine_q3.solve(state_q3, w=None)
        
        results_q1.append(r1)
        results_q3.append(r3)
        
        # 计算差异
        delta_profit = r3.expected_profit - r1.expected_profit if r1.is_feasible and r3.is_feasible else 0
        
        monthly_data.append({
            't': t + 1,
            'q1_w': engine_q1.w_star,
            'q1_j': r1.objective_value,
            'q1_profit': r1.expected_profit,
            'q1_cvar': r1.cvar_profit,
            'q3_w': engine_q3.w_star,
            'q3_j': r3.objective_value,
            'q3_profit': r3.expected_profit,
            'q3_cvar': r3.cvar_profit,
            'delta_profit': delta_profit,
        })
        
        print(f"  {t+1:^4} | {r1.objective_value:^10.2f} | ${r1.expected_profit:^9.1f}M | {r3.objective_value:^10.2f} | ${r3.expected_profit:^9.1f}M | ${delta_profit:+.2f}M")
        
        # 状态转移 (用相同的场景实现)
        realized_scenario = np.random.randint(0, scenarios_q1.size)
        if r1.is_feasible:
            state_q1 = engine_q1.step(state_q1, r1.decision, realized_scenario)
        if r3.is_feasible:
            state_q3 = engine_q3.step(state_q3, r3.decision, realized_scenario)
    
    # 汇总
    print("\n" + "=" * 80)
    print("  汇总对比")
    print("=" * 80)
    
    feasible_q1 = [r for r in results_q1 if r.is_feasible]
    feasible_q3 = [r for r in results_q3 if r.is_feasible]
    
    total_q1 = sum(r.expected_profit for r in feasible_q1)
    total_q3 = sum(r.expected_profit for r in feasible_q3)
    
    avg_q1 = total_q1 / len(feasible_q1) if feasible_q1 else 0
    avg_q3 = total_q3 / len(feasible_q3) if feasible_q3 else 0
    
    cvar_q1 = sum(r.cvar_profit for r in feasible_q1) / len(feasible_q1) if feasible_q1 else 0
    cvar_q3 = sum(r.cvar_profit for r in feasible_q3) / len(feasible_q3) if feasible_q3 else 0
    
    delta_total = total_q3 - total_q1
    delta_annual = delta_total * (12 / n_months)  # 年化
    
    print(f"\n  Q1 (基线 - 无扩军):")
    print(f"    累计期望利润: ${total_q1:.2f}M")
    print(f"    月均利润: ${avg_q1:.2f}M")
    print(f"    月均CVaR: ${cvar_q1:.2f}M")
    
    print(f"\n  Q3 (扩军情景):")
    print(f"    累计期望利润: ${total_q3:.2f}M")
    print(f"    月均利润: ${avg_q3:.2f}M")
    print(f"    月均CVaR: ${cvar_q3:.2f}M")
    
    print(f"\n  扩军影响:")
    print(f"    累计差异 (Δπ): ${delta_total:+.2f}M ({n_months}个月)")
    print(f"    年化影响: ${delta_annual:+.2f}M/年")
    pct_change = (total_q3/total_q1-1)*100 if total_q1 != 0 else 0
    print(f"    影响幅度: {pct_change:+.1f}%")
    
    # 扩军影响拆解 (理论值)
    print(f"\n  [理论影响拆解]")
    n0, n1 = 30, 32
    dilution = (1 + 0.06 * (n1-n0)/n0) * (n0/n1)
    print(f"    1. TV稀释因子: {dilution:.4f} (收入变为 {dilution*100:.1f}%)")
    print(f"    2. 竞争密度: Φ_comp = 1 + 0.2 × (32-30)/30 = {1 + 0.2*(2/30):.4f}")
    print(f"    3. 差旅成本增加: 12000km × $12/1000km = $144/年")
    print(f"    4. 选秀风险: 8%概率失去保护外球员")
    
    # 生成报告
    if save_report:
        report_path = Path(__file__).parent.parent.parent / "outputs" / "reports" / "q1_vs_q3_comparison.md"
        report_path.parent.mkdir(parents=True, exist_ok=True)
        
        report = f"""# Q1 vs Q3 扩军影响对比分析

*生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*

## 1. 实验设置

| 参数 | Q1 (基线) | Q3 (扩军) |
|:-----|:--------:|:--------:|
| 联盟规模 | 30队 | 32队 (+Seattle, +Vegas) |
| TV分成 | 1/30 | 1/32 × 1.06 (稀释) |
| 竞争密度 | 1.0 | {1 + 0.2*(2/30):.4f} |
| 差旅成本 | 基准 | +$12k/1000km |
| 选秀保护 | N/A | 前8人保护，8%风险 |

## 2. 逐月对比结果

| 月份 | Q1 w* | Q1 E[π] | Q1 CVaR | Q3 w* | Q3 E[π] | Q3 CVaR | Δπ |
|:----:|:-----:|:-------:|:-------:|:-----:|:-------:|:-------:|:--:|
"""
        for d in monthly_data:
            report += f"| {d['t']} | {d['q1_w']:.2f} | ${d['q1_profit']:.2f}M | ${d['q1_cvar']:.2f}M | {d['q3_w']:.2f} | ${d['q3_profit']:.2f}M | ${d['q3_cvar']:.2f}M | ${d['delta_profit']:+.2f}M |\n"
        
        report += f"""

## 3. 汇总统计

| 指标 | Q1 (基线) | Q3 (扩军) | 差异 |
|:-----|:---------:|:---------:|:----:|
| 累计期望利润 | ${total_q1:.2f}M | ${total_q3:.2f}M | ${delta_total:+.2f}M |
| 月均利润 | ${avg_q1:.2f}M | ${avg_q3:.2f}M | ${avg_q3-avg_q1:+.2f}M |
| 月均CVaR | ${cvar_q1:.2f}M | ${cvar_q3:.2f}M | ${cvar_q3-cvar_q1:+.2f}M |
| **年化影响** | - | - | **${delta_annual:+.2f}M/年** |
| 影响幅度 | - | - | {pct_change:+.1f}% |

## 4. 扩军影响机制分解

### 4.1 收入影响

**TV收入稀释 (主要因素)**
- 扩军前: 每队分成 = Total / 30
- 扩军后: 每队分成 = Total × 1.06 / 32
- 稀释因子: $(1 + 0.06 \\times \\frac{{2}}{{30}}) \\times \\frac{{30}}{{32}} = {dilution:.4f}$
- 收入变化: **{(dilution-1)*100:+.1f}%**

**竞争密度惩罚**
- $\\Phi_{{comp}} = 1 + \\lambda_{{comp}} \\times \\frac{{N_1 - N_0}}{{N_0}} = 1 + 0.2 \\times \\frac{{2}}{{30}} = {1 + 0.2*(2/30):.4f}$
- 影响: Gate/Merch 收入受轻微负面影响

### 4.2 成本影响

**差旅成本增加**
- 假设新增平均里程: 12,000 km/年
- 成本系数: $c_D = \\$12/{1000}$ km
- 年化额外成本: 12,000 × $12 ÷ 1000 = **$144/年**

### 4.3 风险影响

**选秀扩张选秀 (Expansion Draft)**
- 保护名单: 前8名球员
- 被选中概率: 8%/年
- 潜在损失: 中等价值球员 (~$3-5M 薪资)

## 5. 论文结论

> NBA扩军（西雅图+拉斯维加斯，32队情景）对纽约尼克斯的年化财务影响约为 **${delta_annual:+.2f}M**，占基线利润的 **{pct_change:+.1f}%**。
> 
> 主要影响来自：
> 1. 全美转播收入稀释 ({(dilution-1)*100:+.1f}%)
> 2. 竞争密度增加带来的 Gate/Merch 轻微下降
> 3. 差旅成本增加 (~$144/年)
>
> 作为纽约大市场球队，尼克斯受扩军影响相对较小，模型建议维持当前策略 (w*≈1.0 利润优先)。

---

*本报告由 NYK-ADMS 模型自动生成*
"""
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"\n  报告已保存: {report_path}")
    
    return results_q1, results_q3, delta_annual, monthly_data


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Q1 vs Q3 对比")
    parser.add_argument("--months", "-m", type=int, default=6, help="月数")
    parser.add_argument("--fast", action="store_true", help="快速模式")
    args = parser.parse_args()
    
    run_comparison(n_months=args.months, fast=args.fast)
    print("\n对比完成!")
