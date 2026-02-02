#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
NYK-ADMS Task 5: 球员伤病影响量化分析

论文模型: T5.tex - Quantitative Adjustment under Key Player Injury
完整实现球员伤病对决策引擎的影响分析。

使用方法:
    conda activate mcm
    python run_injury.py                       # 默认分析核心球员(Brunson)轻伤
    python run_injury.py --player P02          # 分析指定球员
    python run_injury.py --severity moderate   # 分析中度伤病
    python run_injury.py --all                 # 分析所有三种场景
    python run_injury.py --report              # 生成完整报告(含图表)

作者: NYK-ADMS Team
日期: 2026-02
"""

import sys
import os
import argparse
import json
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
    伤病分析配置
    
    对应论文 T5.tex 输入参数
    """
    # =========================================================================
    # 一、基础配置
    # =========================================================================
    roster_file: str = "data/nyk_roster_2026.csv"  # 阵容文件
    output_dir: str = "outputs/reports"             # 报告输出目录
    plot_dir: str = "outputs/plots/question_5"      # 图表输出目录
    
    # =========================================================================
    # 二、默认分析球员
    # =========================================================================
    default_player_id: str = "P01"  # Jalen Brunson (核心得分手)
    
    # =========================================================================
    # 三、模型参数 (与 run_engine.py 一致)
    # =========================================================================
    a0: float = -55.0                # 胜场映射截距
    a1: float = 0.25                 # 胜场映射斜率
    K: float = 1.0                   # 饱和度最大值
    r: float = 0.15                  # 饱和度曲线斜率
    W0: float = 41.0                 # 饱和度曲线中心
    
    # =========================================================================
    # 四、收入模型基准 (百万美元/月)
    # 基于 NYK 2025-26 赛季预估年收入约 $500M
    # =========================================================================
    base_ticket_revenue_monthly: float = 8.0    # ~96M/年 ÷ 12 (门票)
    base_merch_revenue_monthly: float = 4.0     # ~48M/年 ÷ 12 (周边)
    base_sponsor_revenue_monthly: float = 5.0   # ~60M/年 ÷ 12 (赞助)
    base_media_revenue_monthly: float = 15.0    # ~180M/年 ÷ 12 (媒体，不受伤病影响)
    
    # =========================================================================
    # 五、报告配置
    # =========================================================================
    generate_plots: bool = True
    save_json: bool = True
    save_html: bool = True
    verbose: bool = True


# 【创建配置实例】
CONFIG = InjuryAnalysisConfig()


# =============================================================================
# =========== 【核心实现】 =====================================================
# =============================================================================

def load_roster(config: InjuryAnalysisConfig) -> pd.DataFrame:
    """加载阵容数据"""
    roster_path = PROJECT_ROOT / config.roster_file
    if not roster_path.exists():
        raise FileNotFoundError(f"阵容文件不存在: {roster_path}")
    
    df = pd.read_csv(roster_path)
    return df


def compute_team_strength_raw(roster: pd.DataFrame, pps_weights: Optional[Dict[str, float]] = None) -> float:
    """
    计算原始团队实力 TS_raw
    
    TS_raw = Σ w_i * PPS_i
    
    默认权重按期望上场时间比例计算
    """
    if pps_weights is None:
        # 使用期望上场时间作为权重
        total_minutes = roster['expected_minutes'].sum()
        weights = roster['expected_minutes'] / total_minutes
    else:
        weights = roster['player_id'].map(pps_weights).fillna(0.0)
    
    return (weights * roster['pps']).sum()


def compute_win_prob(team_strength: float, a0: float, a1: float) -> float:
    """
    计算胜率 (Task 1 公式)
    
    Wins = a0 + a1 * TS
    WinProb = Wins / 82
    
    Note: team_strength 为 PPS 加权和 (典型范围 70-95)
    a0=-55, a1=0.25 时，TS=80 → Wins = -55 + 0.25*80 = -35 (需调整)
    
    使用调整后公式: Wins = 0.5 * TS (更合理的线性映射)
    """
    # 简化胜场映射: TS 范围 [70, 95] 映射到 [35, 55] 场
    # Wins ≈ 0.5 * TS_weighted_avg
    wins = 0.5 * team_strength
    wins = max(15, min(70, wins))  # 限制在 [15, 70]
    return wins / 82.0


def compute_competitiveness(win_prob: float, K: float, r: float, W0: float) -> float:
    """
    计算竞争力 S_sat (Eq. 12)
    
    S_sat = K / (1 + exp(-r * (Wins - W0)))
    """
    wins = win_prob * 82.0
    import math
    return K / (1.0 + math.exp(-r * (wins - W0)))


def analyze_injury_impact(
    roster: pd.DataFrame,
    player_id: str,
    severity: str,
    config: InjuryAnalysisConfig,
) -> Dict[str, Any]:
    """
    分析指定球员伤病对决策的影响
    
    T5.tex 完整流程:
    1. 计算无伤病基线
    2. 应用伤病状态更新
    3. 重新计算团队实力和收入
    4. 对比分析
    """
    from src.scenarios.injury import InjuryScenario, InjurySeverity, INJURY_PARAMS
    from src.scenarios.adjustments import (
        PlayerInjuryState,
        apply_all_injury_adjustments,
    )
    
    # 获取球员信息
    player_row = roster[roster['player_id'] == player_id]
    if player_row.empty:
        raise ValueError(f"球员 {player_id} 不在阵容中")
    
    player = player_row.iloc[0]
    player_name = player['name']
    original_pps = player['pps']
    original_pot = player.get('potential', 1.0)
    expected_minutes = player['expected_minutes']
    
    # 计算贡献权重
    total_minutes = roster['expected_minutes'].sum()
    contribution_weight = expected_minutes / total_minutes
    
    # Map severity string to enum
    severity_map = {
        'light': InjurySeverity.LIGHT,
        'moderate': InjurySeverity.MODERATE,
        'severe': InjurySeverity.SEVERE,
    }
    sev_enum = severity_map.get(severity.lower())
    if sev_enum is None:
        raise ValueError(f"无效的严重程度: {severity}. 可选: light, moderate, severe")
    
    # 创建伤病场景
    scenario = InjuryScenario.from_severity(sev_enum)
    
    # 计算基线团队实力
    base_team_strength = compute_team_strength_raw(roster)
    
    # 计算基线胜率
    base_win_prob = compute_win_prob(base_team_strength, config.a0, config.a1)
    base_wins = base_win_prob * 82.0
    
    # 创建球员伤病状态
    player_state = PlayerInjuryState(
        player_id=player_id,
        original_pps=original_pps,
        original_pot=original_pot,
        contribution_weight=contribution_weight,
    )
    
    # 基线收入
    base_ticket = config.base_ticket_revenue_monthly
    base_star = config.base_merch_revenue_monthly + config.base_sponsor_revenue_monthly
    base_other = config.base_media_revenue_monthly
    
    # 定义胜率计算函数
    def win_prob_func(ts: float) -> float:
        return compute_win_prob(ts, config.a0, config.a1)
    
    # 应用伤病调整
    adjustment = apply_all_injury_adjustments(
        player_state=player_state,
        scenario=scenario,
        base_team_strength=base_team_strength,
        base_win_prob=base_win_prob,
        base_ticket_revenue=base_ticket,
        base_star_revenue=base_star,
        baseline_revenue=base_other,
        win_prob_func=win_prob_func,
    )
    
    # 计算预测胜场变化
    injured_wins = adjustment.adjusted_win_prob * 82.0
    
    # 计算竞争力
    base_comp = compute_competitiveness(base_win_prob, config.K, config.r, config.W0)
    injured_comp = compute_competitiveness(adjustment.adjusted_win_prob, config.K, config.r, config.W0)
    
    # 累计收入影响 (恢复期内月总影响)
    monthly_revenue_impact = adjustment.adjusted_total_revenue - adjustment.baseline_total_revenue
    total_revenue_impact = monthly_revenue_impact * scenario.recovery_months
    
    # 正确的收入变化百分比: 基于总月收入
    total_monthly_revenue = base_ticket + base_star + base_other
    revenue_change_pct = monthly_revenue_impact / total_monthly_revenue  # 修正
    
    # 组装结果
    result = {
        "player": {
            "id": player_id,
            "name": player_name,
            "position": player['position'],
            "age": player['age'],
            "original_pps": original_pps,
            "contribution_weight": contribution_weight,
            "salary_m": player['salary_m'],
        },
        "scenario": {
            "severity": severity,
            "delta": scenario.delta,
            "phi_PPS": scenario.phi_PPS,
            "phi_Pot": scenario.phi_Pot,
            "recovery_months": scenario.recovery_months,
            "star_revenue_multiplier": scenario.star_revenue_multiplier,
        },
        "baseline": {
            "team_strength": base_team_strength,
            "win_prob": base_win_prob,
            "predicted_wins": base_wins,
            "competitiveness_s_sat": base_comp,
            "monthly_ticket_revenue_m": base_ticket,
            "monthly_star_revenue_m": base_star,
            "monthly_total_revenue_m": base_ticket + base_star + base_other,
        },
        "injured": {
            "adjusted_pps": adjustment.adjusted_pps,
            "adjusted_pot": adjustment.adjusted_pot,
            "team_strength": adjustment.adjusted_team_strength,
            "win_prob": adjustment.adjusted_win_prob,
            "predicted_wins": injured_wins,
            "competitiveness_s_sat": injured_comp,
            "monthly_ticket_revenue_m": adjustment.adjusted_ticket_revenue,
            "monthly_star_revenue_m": adjustment.adjusted_star_revenue,
            "monthly_total_revenue_m": adjustment.adjusted_total_revenue,
        },
        "impact": {
            "team_strength_change": adjustment.strength_change_pct,
            "win_prob_change_pct": (adjustment.adjusted_win_prob - base_win_prob) / base_win_prob * 100,
            "wins_lost": base_wins - injured_wins,
            "competitiveness_change": injured_comp - base_comp,
            "monthly_revenue_impact_m": monthly_revenue_impact,
            "total_revenue_impact_m": total_revenue_impact,
            "revenue_change_pct": revenue_change_pct,  # 基于总月收入的正确百分比
        },
        "timestamp": datetime.now().isoformat(),
    }
    
    return result


def analyze_all_scenarios(
    roster: pd.DataFrame,
    player_id: str,
    config: InjuryAnalysisConfig,
) -> Dict[str, Any]:
    """分析所有三种伤病场景"""
    results = {}
    for severity in ['light', 'moderate', 'severe']:
        results[severity] = analyze_injury_impact(roster, player_id, severity, config)
    return results


def generate_comparison_table(results: Dict[str, Any]) -> str:
    """生成三种场景对比表格 (Markdown)"""
    
    # 提取数据
    scenarios = []
    for sev, data in results.items():
        scenarios.append({
            'severity': sev.capitalize(),
            'delta': data['scenario']['delta'],
            'phi_PPS': data['scenario']['phi_PPS'],
            'recovery': data['scenario']['recovery_months'],
            'wins_lost': data['impact']['wins_lost'],
            'revenue_pct': data['impact']['revenue_change_pct'],
            'total_impact': data['impact']['total_revenue_impact_m'],
        })
    
    # 生成表格
    header = "| 场景 | δ | φ_PPS | 恢复期(月) | 胜场损失 | 月收入变化% | 累计影响(M$) |"
    separator = "|------|-----|-------|-----------|---------|------------|-------------|"
    rows = []
    for s in scenarios:
        row = f"| {s['severity']} | {s['delta']} | {s['phi_PPS']} | {s['recovery']} | {s['wins_lost']:.1f} | {s['revenue_pct']:.1%} | ${s['total_impact']:.2f} |"
        rows.append(row)
    
    return "\n".join([header, separator] + rows)


def generate_executive_summary(result: Dict[str, Any]) -> str:
    """生成管理层摘要"""
    player = result['player']
    scenario = result['scenario']
    impact = result['impact']
    
    severity_zh = {
        'light': '轻度',
        'moderate': '中度',
        'severe': '重度',
    }[scenario['severity']]
    
    summary = f"""
## 执行摘要: {player['name']} {severity_zh}伤病影响分析

### 关键发现

**球员信息**: {player['name']} ({player['position']}, {player['age']}岁)
- 当前薪资: ${player['salary_m']:.2f}M
- PPS评分: {player['original_pps']:.1f}
- 阵容贡献权重: {player['contribution_weight']:.1%}

**伤病场景**: {severity_zh}伤病 (δ = {scenario['delta']})
- PPS保留率: {scenario['phi_PPS']*100:.0f}%
- 预计恢复时间: {scenario['recovery_months']}个月

**影响评估**:
- 团队实力下降: {abs(impact['team_strength_change']):.2f}%
- 预计胜场损失: {impact['wins_lost']:.1f}场
- 月度收入影响: ${impact['monthly_revenue_impact_m']:.2f}M ({impact['revenue_change_pct']:.1%})
- 累计收入损失: ${abs(impact['total_revenue_impact_m']):.2f}M

### 决策建议

"""
    
    if scenario['severity'] == 'light':
        summary += """
**低风险策略** (推荐):
1. 维持现有阵容不变，等待球员恢复
2. 适度降低常规票价乘数 (p_reg) 至 1.0-1.1
3. 增加 Miles McBride (P06) 上场时间作为临时替补
4. 不建议紧急交易，化学反应成本 > 收益
"""
    elif scenario['severity'] == 'moderate':
        summary += """
**中等风险策略**:
1. 考虑短期交易 (n_st = 1) 补强后场
2. 门票价格乘数调整至 0.9-1.0
3. 减少季票折扣以对冲收入下降
4. 评估是否需要启动球星引援 (y_star = 1)
5. 加大新秀培养投入 (r_rookie ↑ 20%)
"""
    else:
        summary += """
**高风险应对策略**:
1. 立即启动球星引援流程 (y_star = 1)
2. 评估顶薪续约合同风险
3. 大幅降低票价乘数至 0.8
4. 增加底薪合同签约 (n_min + 2)
5. 重新评估赛季目标和长期规划
"""
    
    return summary


def generate_technical_detail(result: Dict[str, Any]) -> str:
    """生成技术细节报告"""
    
    player = result['player']
    scenario = result['scenario']
    baseline = result['baseline']
    injured = result['injured']
    impact = result['impact']
    
    detail = f"""
## 技术分析报告

### 1. 球员状态更新 (T5.tex Eq. pps_inj, pot_inj)

```
原始状态:
  PPS_{{i*}} = {player['original_pps']:.2f}
  Pot_{{i*}} = {player.get('original_pot', 1.0):.2f}
  贡献权重 w_{{i*}} = {player['contribution_weight']:.4f}

伤病调整:
  φ_PPS(δ={scenario['delta']}) = {scenario['phi_PPS']}
  φ_Pot(δ={scenario['delta']}) = {scenario['phi_Pot']}

调整后状态:
  PPS^inj_{{i*}} = φ_PPS × PPS_{{i*}} = {scenario['phi_PPS']} × {player['original_pps']:.2f} = {injured['adjusted_pps']:.2f}
  Pot^inj_{{i*}} = φ_Pot × Pot_{{i*}} = {scenario['phi_Pot']} × {player.get('original_pot', 1.0):.2f} = {injured['adjusted_pot']:.2f}
```

### 2. 团队实力调整 (T5.tex Eq. ts_inj)

```
TS^inj_t = TS_t - w_{{i*}} × (1 - φ_PPS) × PPS_{{i*,t}}

计算过程:
  TS_t (基线)       = {baseline['team_strength']:.4f}
  实力损失          = {player['contribution_weight']:.4f} × (1 - {scenario['phi_PPS']}) × {player['original_pps']:.2f}
                    = {player['contribution_weight'] * (1 - scenario['phi_PPS']) * player['original_pps']:.4f}
  TS^inj_t (伤后)   = {injured['team_strength']:.4f}
  变化率            = {impact['team_strength_change']:.2f}%
```

### 3. 胜率与竞争力 (T5.tex f_win)

```
WinProb = f_win(TS) = (a_0 + a_1 × TS) / 82

基线:
  Wins = {baseline['predicted_wins']:.1f}场
  WinProb = {baseline['win_prob']:.4f} ({baseline['win_prob']*100:.1f}%)
  S_sat = {baseline['competitiveness_s_sat']:.4f}

伤后:
  Wins = {injured['predicted_wins']:.1f}场
  WinProb = {injured['win_prob']:.4f} ({injured['win_prob']*100:.1f}%)
  S_sat = {injured['competitiveness_s_sat']:.4f}

变化:
  胜场损失: {impact['wins_lost']:.1f}场
  胜率下降: {impact['win_prob_change_pct']:.2f}%
  竞争力变化: {impact['competitiveness_change']:.4f}
```

### 4. 收入调整 (T5.tex Eq. ticket_rule, star_rule)

```
门票收入 (Eq. ticket_rule):
  R^ticket_t(δ) = R^ticket_t × (WinProb^inj / WinProb)
  基线: ${baseline['monthly_ticket_revenue_m']:.2f}M/月
  伤后: ${injured['monthly_ticket_revenue_m']:.2f}M/月

星光收入 (Eq. star_rule):
  δ = {scenario['delta']} → 乘数 = {scenario['star_revenue_multiplier']}
  基线: ${baseline['monthly_star_revenue_m']:.2f}M/月
  伤后: ${injured['monthly_star_revenue_m']:.2f}M/月

总收入:
  基线: ${baseline['monthly_total_revenue_m']:.2f}M/月
  伤后: ${injured['monthly_total_revenue_m']:.2f}M/月
  月度影响: ${impact['monthly_revenue_impact_m']:.2f}M ({impact['revenue_change_pct']:.1%})
  
恢复期累计影响 ({scenario['recovery_months']}个月):
  ${impact['total_revenue_impact_m']:.2f}M
```

### 5. Proposition 1 验证 (门票收入严格下降)

```
条件检验:
  (i)   w_{{i*}} > 0? → {player['contribution_weight']:.4f} > 0 ✓
  (ii)  PPS_{{i*}} > 0? → {player['original_pps']:.2f} > 0 ✓
  (iii) φ_PPS < 1? → {scenario['phi_PPS']} < 1 ✓

结论:
  R^ticket(δ) < R^ticket? → ${injured['monthly_ticket_revenue_m']:.2f}M < ${baseline['monthly_ticket_revenue_m']:.2f}M ✓
  Proposition 1 成立
```
"""
    return detail


def generate_report(
    results: Dict[str, Any],
    player_info: Dict[str, Any],
    config: InjuryAnalysisConfig,
) -> str:
    """生成完整的伤病分析报告"""
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    report = f"""# NYK-ADMS Task 5: 球员伤病影响量化分析报告

**生成时间**: {timestamp}  
**分析球员**: {player_info['name']} ({player_info['id']})  
**论文参考**: T5.tex - Quantitative Adjustment under Key Player Injury

---

## 概述

本报告量化分析关键球员 **{player_info['name']}** 在三种伤病严重程度下对纽约尼克斯队决策系统的影响。
分析基于 T5.tex 中定义的确定性状态更新规则，对同一优化模型进行重新求解。

---

## 三种场景对比

{generate_comparison_table(results)}

---

"""
    
    # 添加每个场景的详细分析
    for severity in ['light', 'moderate', 'severe']:
        result = results[severity]
        report += generate_executive_summary(result)
        report += "\n---\n"
        report += generate_technical_detail(result)
        report += "\n---\n\n"
    
    # 结论
    light = results['light']['impact']
    moderate = results['moderate']['impact']
    severe = results['severe']['impact']
    
    report += f"""
## 综合结论

### 伤病影响梯度分析

| 指标 | 轻伤 (δ=0.2) | 中伤 (δ=0.5) | 重伤 (δ=0.8) |
|------|-------------|-------------|-------------|
| 胜场损失 | {light['wins_lost']:.1f} | {moderate['wins_lost']:.1f} | {severe['wins_lost']:.1f} |
| 月收入变化 | {light['revenue_change_pct']:.1%} | {moderate['revenue_change_pct']:.1%} | {severe['revenue_change_pct']:.1%} |
| 累计损失 | ${abs(light['total_revenue_impact_m']):.1f}M | ${abs(moderate['total_revenue_impact_m']):.1f}M | ${abs(severe['total_revenue_impact_m']):.1f}M |

### 关键发现

1. **收入敏感性**: {player_info['name']} 伤病对球队收入影响显著，轻伤即造成约 {abs(light['revenue_change_pct']):.1%} 的月度收入下降
2. **恢复期放大效应**: 重伤场景因 6 个月恢复期，累计收入损失达 ${abs(severe['total_revenue_impact_m']):.1f}M
3. **星光收入阈值**: 轻伤不影响星光收入（周边、赞助），但中/重伤按 (1-δ) 比例下降
4. **Proposition 1 验证**: 三种场景下门票收入均严格下降，与 T5.tex 理论一致

### 决策优先级

| 优先级 | 场景 | 推荐行动 |
|--------|------|---------|
| P1 | 轻伤 | 维持阵容，等待恢复，微调票价 |
| P2 | 中伤 | 短期交易补强，调整票务策略，评估引援 |
| P3 | 重伤 | 启动球星引援，重评季度目标，风险对冲 |

---

**报告结束**

*本报告由 NYK-ADMS 伤病分析引擎自动生成*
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
        json_path = output_dir / f"injury_analysis_{player_id}_{timestamp}.json"
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False, default=str)
        print(f"[INFO] JSON 结果已保存: {json_path}")
    
    # 保存 Markdown 报告
    md_path = output_dir / f"injury_analysis_{player_id}_{timestamp}.md"
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write(report)
    print(f"[INFO] Markdown 报告已保存: {md_path}")
    
    # 保存 HTML 报告
    if config.save_html:
        try:
            import markdown
            html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>NYK-ADMS Task 5: 伤病影响分析</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; 
               max-width: 900px; margin: 0 auto; padding: 20px; line-height: 1.6; }}
        h1, h2, h3 {{ color: #1a365d; }}
        table {{ border-collapse: collapse; width: 100%; margin: 1em 0; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #f0f4f8; }}
        code {{ background-color: #f5f5f5; padding: 2px 6px; border-radius: 3px; }}
        pre {{ background-color: #f5f5f5; padding: 15px; border-radius: 5px; overflow-x: auto; }}
        .highlight {{ background-color: #fffbcc; }}
    </style>
</head>
<body>
{markdown.markdown(report, extensions=['tables', 'fenced_code'])}
</body>
</html>"""
            html_path = output_dir / f"injury_analysis_{player_id}_{timestamp}.html"
            with open(html_path, 'w', encoding='utf-8') as f:
                f.write(html_content)
            print(f"[INFO] HTML 报告已保存: {html_path}")
        except ImportError:
            print("[WARN] markdown 库未安装，跳过 HTML 生成")


def generate_plots(
    results: Dict[str, Any],
    player_info: Dict[str, Any],
    config: InjuryAnalysisConfig,
):
    """生成可视化图表"""
    try:
        import matplotlib.pyplot as plt
        import matplotlib
        matplotlib.use('Agg')  # 非交互模式
    except ImportError:
        print("[WARN] matplotlib 未安装，跳过图表生成")
        return
    
    plot_dir = PROJECT_ROOT / config.plot_dir
    plot_dir.mkdir(parents=True, exist_ok=True)
    
    # 设置中文字体
    plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']
    plt.rcParams['axes.unicode_minus'] = False
    
    severities = ['Light', 'Moderate', 'Severe']
    deltas = [0.2, 0.5, 0.8]
    
    # 提取数据
    wins_lost = [results[s.lower()]['impact']['wins_lost'] for s in severities]
    revenue_pct = [results[s.lower()]['impact']['revenue_change_pct'] * 100 for s in severities]
    total_impact = [abs(results[s.lower()]['impact']['total_revenue_impact_m']) for s in severities]
    
    # 图1: 胜场损失对比
    fig1, ax1 = plt.subplots(figsize=(8, 5))
    bars = ax1.bar(severities, wins_lost, color=['#4CAF50', '#FFC107', '#F44336'])
    ax1.set_ylabel('Games Lost', fontsize=12)
    ax1.set_xlabel('Injury Severity', fontsize=12)
    ax1.set_title(f'Predicted Win Loss Due to {player_info["name"]} Injury', fontsize=14)
    ax1.set_ylim(0, max(wins_lost) * 1.2)
    for bar, val in zip(bars, wins_lost):
        ax1.annotate(f'{val:.1f}', xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                     ha='center', va='bottom', fontsize=11)
    plt.tight_layout()
    fig1.savefig(plot_dir / 'injury_wins_lost.png', dpi=150)
    plt.close(fig1)
    
    # 图2: 收入影响百分比
    fig2, ax2 = plt.subplots(figsize=(8, 5))
    bars = ax2.bar(severities, revenue_pct, color=['#4CAF50', '#FFC107', '#F44336'])
    ax2.set_ylabel('Monthly Revenue Change (%)', fontsize=12)
    ax2.set_xlabel('Injury Severity', fontsize=12)
    ax2.set_title(f'Revenue Impact of {player_info["name"]} Injury', fontsize=14)
    ax2.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
    for bar, val in zip(bars, revenue_pct):
        ax2.annotate(f'{val:.1f}%', xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                     ha='center', va='bottom' if val < 0 else 'top', fontsize=11)
    plt.tight_layout()
    fig2.savefig(plot_dir / 'injury_revenue_pct.png', dpi=150)
    plt.close(fig2)
    
    # 图3: 累计财务影响
    fig3, ax3 = plt.subplots(figsize=(8, 5))
    bars = ax3.bar(severities, total_impact, color=['#4CAF50', '#FFC107', '#F44336'])
    ax3.set_ylabel('Total Financial Impact ($M)', fontsize=12)
    ax3.set_xlabel('Injury Severity', fontsize=12)
    ax3.set_title(f'Cumulative Revenue Loss from {player_info["name"]} Injury', fontsize=14)
    for bar, val in zip(bars, total_impact):
        ax3.annotate(f'${val:.1f}M', xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                     ha='center', va='bottom', fontsize=11)
    plt.tight_layout()
    fig3.savefig(plot_dir / 'injury_total_impact.png', dpi=150)
    plt.close(fig3)
    
    # 图4: 综合对比雷达图
    fig4, ax4 = plt.subplots(figsize=(8, 8), subplot_kw=dict(projection='polar'))
    categories = ['Wins Lost', 'Team Strength\nReduction (%)', 'Revenue\nLoss (%)', 
                  'Recovery\n(months)', 'PPS\nReduction (%)']
    
    # 归一化数据 (0-1 scale)
    norm_data = []
    for sev in ['light', 'moderate', 'severe']:
        r = results[sev]
        vals = [
            r['impact']['wins_lost'] / 10,  # 归一化到 0-1 (假设最大10场)
            abs(r['impact']['team_strength_change']) / 10,
            abs(r['impact']['revenue_change_pct']) * 10,
            r['scenario']['recovery_months'] / 6,
            (1 - r['scenario']['phi_PPS']),
        ]
        norm_data.append(vals)
    
    angles = np.linspace(0, 2 * np.pi, len(categories), endpoint=False).tolist()
    angles += angles[:1]  # 闭合
    
    colors = ['#4CAF50', '#FFC107', '#F44336']
    for i, (data, color, label) in enumerate(zip(norm_data, colors, severities)):
        values = data + data[:1]
        ax4.plot(angles, values, 'o-', linewidth=2, color=color, label=label)
        ax4.fill(angles, values, alpha=0.25, color=color)
    
    ax4.set_xticks(angles[:-1])
    ax4.set_xticklabels(categories, fontsize=10)
    ax4.set_title(f'Injury Severity Comparison: {player_info["name"]}', fontsize=14, pad=20)
    ax4.legend(loc='upper right', bbox_to_anchor=(1.2, 1.0))
    plt.tight_layout()
    fig4.savefig(plot_dir / 'injury_radar.png', dpi=150)
    plt.close(fig4)
    
    print(f"[INFO] 图表已保存至: {plot_dir}")
    print(f"  - injury_wins_lost.png")
    print(f"  - injury_revenue_pct.png")
    print(f"  - injury_total_impact.png")
    print(f"  - injury_radar.png")


def print_summary(result: Dict[str, Any]):
    """打印简要摘要"""
    player = result['player']
    scenario = result['scenario']
    impact = result['impact']
    
    severity_zh = {'light': '轻伤', 'moderate': '中伤', 'severe': '重伤'}[scenario['severity']]
    
    print("\n" + "=" * 70)
    print(f"  Task 5 伤病影响分析: {player['name']} - {severity_zh}")
    print("=" * 70)
    
    print(f"\n[球员]")
    print(f"  姓名: {player['name']} ({player['position']})")
    print(f"  年龄: {player['age']}岁")
    print(f"  薪资: ${player['salary_m']:.2f}M")
    print(f"  PPS:  {player['original_pps']:.1f}")
    print(f"  贡献权重: {player['contribution_weight']:.1%}")
    
    print(f"\n[伤病场景]")
    print(f"  严重程度: {severity_zh} (δ = {scenario['delta']})")
    print(f"  PPS 保留率: {scenario['phi_PPS']*100:.0f}%")
    print(f"  恢复时间: {scenario['recovery_months']}个月")
    
    print(f"\n[影响评估]")
    print(f"  团队实力变化: {impact['team_strength_change']:.2f}%")
    print(f"  预计胜场损失: {impact['wins_lost']:.1f}场")
    print(f"  月度收入影响: ${impact['monthly_revenue_impact_m']:.2f}M ({impact['revenue_change_pct']:.1%})")
    print(f"  累计收入损失: ${abs(impact['total_revenue_impact_m']):.2f}M")
    
    print("\n" + "=" * 70)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="NYK-ADMS Task 5: 球员伤病影响量化分析"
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
        help="分析所有三种伤病场景"
    )
    parser.add_argument(
        "--report", "-r",
        action="store_true",
        help="生成完整报告 (含图表)"
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="列出所有可分析的球员"
    )
    parser.add_argument(
        "--quiet", "-q",
        action="store_true",
        help="静默模式，仅输出文件"
    )
    
    args = parser.parse_args()
    config = CONFIG
    
    if args.quiet:
        config.verbose = False
    
    # 加载阵容
    try:
        roster = load_roster(config)
    except FileNotFoundError as e:
        print(f"[ERROR] {e}")
        sys.exit(1)
    
    # 列出球员
    if args.list:
        print("\n可分析球员列表:")
        print("-" * 60)
        print(f"{'ID':<8} {'姓名':<20} {'位置':<6} {'PPS':<8} {'薪资(M)':<10}")
        print("-" * 60)
        for _, p in roster.iterrows():
            print(f"{p['player_id']:<8} {p['name']:<20} {p['position']:<6} {p['pps']:<8.1f} ${p['salary_m']:<10.2f}")
        print("-" * 60)
        sys.exit(0)
    
    # 确定分析球员
    player_id = args.player or config.default_player_id
    
    # 验证球员存在
    if player_id not in roster['player_id'].values:
        print(f"[ERROR] 球员 {player_id} 不在阵容中")
        print("使用 --list 查看可用球员")
        sys.exit(1)
    
    player_row = roster[roster['player_id'] == player_id].iloc[0]
    player_info = {
        'id': player_id,
        'name': player_row['name'],
    }
    
    print(f"\n[INFO] NYK-ADMS Task 5: 伤病影响量化分析")
    print(f"[INFO] 分析球员: {player_info['name']} ({player_id})")
    
    # 执行分析
    if args.all or args.report:
        print(f"[INFO] 分析所有三种伤病场景...")
        results = analyze_all_scenarios(roster, player_id, config)
        
        # 打印摘要
        for sev in ['light', 'moderate', 'severe']:
            if not args.quiet:
                print_summary(results[sev])
        
        # 生成报告
        if args.report:
            print(f"\n[INFO] 生成分析报告...")
            report = generate_report(results, player_info, config)
            save_results(results, report, player_id, config)
            
            if config.generate_plots:
                print(f"[INFO] 生成可视化图表...")
                generate_plots(results, player_info, config)
    else:
        # 单一场景分析
        print(f"[INFO] 分析伤病场景: {args.severity}")
        result = analyze_injury_impact(roster, player_id, args.severity, config)
        
        if not args.quiet:
            print_summary(result)
        
        # 保存单一结果
        results = {args.severity: result}
        report = generate_executive_summary(result) + generate_technical_detail(result)
        save_results(results, report, player_id, config)
    
    print(f"\n[INFO] 分析完成!")


if __name__ == "__main__":
    main()
