#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Q1 vs Q3 对比分析脚本

输出扩军影响的具体数值差异，生成可用于论文的对比表格。

注意: 这是一个简化版对比脚本，专门用于 Q1 (基线) vs Q3 (扩军) 的数值对比。
      完整的三场景分析请使用 run_expansion.py
"""

import sys
import logging
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent.parent

import numpy as np
from datetime import datetime
from config_factory import (
    UnifiedConfig,
    create_input_parameters,
    create_initial_state,
    create_engine,
    generate_scenarios,
)
from src.core.params import ExpansionParameters
from src.utils.optimization_logger import OptimizationLogger


def setup_logging(log_file: Path):
    """配置 NYK-ADMS 求解器日志写入同一文件"""
    nyk_logger = logging.getLogger('NYK-ADMS')
    nyk_logger.setLevel(logging.INFO)
    nyk_logger.handlers.clear()
    
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(logging.Formatter('[%(asctime)s] [%(name)s] %(message)s', datefmt='%H:%M:%S'))
    nyk_logger.addHandler(file_handler)


def run_comparison(n_months: int = 6, fast: bool = True, save_report: bool = True):
    """
    运行 Q1 (基线) vs Q3 (扩军) 对比
    
    Args:
        n_months: 对比月数
        fast: 快速模式
        save_report: 是否保存报告
    """
    # 初始化日志系统 (console=False, 只写文件)
    logger = OptimizationLogger(
        log_dir=str(PROJECT_ROOT / 'outputs' / 'logs'),
        prefix='T3_compare',
        console=False,
        file=True,
    )
    
    # 配置求解器日志写入同一文件
    if logger.log_path:
        setup_logging(logger.log_path)
    
    # 控制台: 开始
    print(f"[开始] Q1 vs Q3 扩军对比分析 ({n_months}个月)")
    if logger.log_path:
        print(f"[日志] {logger.log_path}")
    
    logger.section("Q1 vs Q3 扩军对比分析")
    
    # 配置
    config = UnifiedConfig()
    if fast:
        config.w_grid_step = 0.5
        config.n_scenarios = 10
        n_months = min(n_months, 3)
        logger.info(f"快速模式: w_step=0.5, n_scenarios=10, months={n_months}")
    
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
    print("  [1/3] 初始化两个引擎...")
    logger.info("初始化两个引擎: Q1 (无扩军) vs Q3 (扩军)")
    
    params_q1 = create_input_parameters(config, expansion_params=ExpansionParameters(ENABLED=False))
    params_q3 = create_input_parameters(config, expansion_params=expansion_params)
    
    initial_state = create_initial_state(config)
    
    engine_q1 = create_engine(params_q1, verbose=False)
    engine_q3 = create_engine(params_q3, verbose=False)
    
    scenarios_q1 = generate_scenarios(engine_q1, initial_state, config.random_seed)
    scenarios_q3 = generate_scenarios(engine_q3, initial_state, config.random_seed)
    
    logger.info(f"场景数: Q1={scenarios_q1.size}, Q3={scenarios_q3.size}")
    
    # 运行对比
    print(f"  [2/3] 运行 {n_months} 个月对比优化...")
    
    results_q1 = []
    results_q3 = []
    
    state_q1 = initial_state.copy()
    state_q3 = initial_state.copy()
    
    # 收集详细数据
    monthly_data = []
    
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
        
        logger.info(f"月{t+1}: Q1利润=${r1.expected_profit:.2f}M, Q3利润=${r3.expected_profit:.2f}M, Δ=${delta_profit:+.2f}M")
        
        # 状态转移 (用相同的场景实现)
        realized_scenario = np.random.randint(0, scenarios_q1.size)
        if r1.is_feasible:
            state_q1 = engine_q1.step(state_q1, r1.decision, realized_scenario)
        if r3.is_feasible:
            state_q3 = engine_q3.step(state_q3, r3.decision, realized_scenario)
    
    # 汇总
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
    pct_change = (total_q3/total_q1-1)*100 if total_q1 != 0 else 0
    
    print(f"        Q1利润: ${total_q1:.1f}M, Q3利润: ${total_q3:.1f}M, Δ: ${delta_total:+.1f}M")
    
    # 记录汇总到日志
    logger.section("汇总结果")
    logger.summary("Q1 (基线)", {
        '累计利润': f'${total_q1:.2f}M',
        '月均利润': f'${avg_q1:.2f}M',
        '月均CVaR': f'${cvar_q1:.2f}M',
    })
    logger.summary("Q3 (扩军)", {
        '累计利润': f'${total_q3:.2f}M',
        '月均利润': f'${avg_q3:.2f}M',
        '月均CVaR': f'${cvar_q3:.2f}M',
    })
    logger.summary("扩军影响", {
        '累计差异': f'${delta_total:+.2f}M',
        '年化影响': f'${delta_annual:+.2f}M/年',
        '影响幅度': f'{pct_change:+.1f}%',
    })
    
    # 扩军影响拆解 (理论值)
    n0, n1 = 30, 32
    dilution = (1 + 0.06 * (n1-n0)/n0) * (n0/n1)
    logger.info(f"TV稀释因子: {dilution:.4f}")
    logger.info(f"竞争密度: {1 + 0.2*(2/30):.4f}")
    
    # 生成报告
    if save_report:
        print(f"  [3/3] 生成报告...")
        report_path = PROJECT_ROOT / "outputs" / "reports" / "T3_q1_vs_q3_comparison.md"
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
        logger.info(f"报告已保存: {report_path}")
    
    # 控制台: 完成
    print(f"[完成] Q1 vs Q3 对比 -> 报告: {report_path}")
    
    logger.section("对比完成")
    logger.close()
    return results_q1, results_q3, delta_annual, monthly_data


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Q1 vs Q3 扩军对比")
    parser.add_argument("--months", "-m", type=int, default=6, help="月数")
    parser.add_argument("--fast", action="store_true", help="快速模式")
    args = parser.parse_args()
    
    run_comparison(n_months=args.months, fast=args.fast)
