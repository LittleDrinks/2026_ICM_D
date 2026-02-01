"""
输出格式化: Year-1 Action Plan 和报告生成

论文章节: Section 7 (Output)
Task: T004, T011 - 扩展输出诊断字段
"""

from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Dict, Any
import json
from datetime import datetime

from src.core.types import Decision
from src.solver.objective import SolverResult


@dataclass
class CVaRDiagnostics:
    """
    CVaR 诊断数据结构 (论文要求输出)
    
    Attributes:
        activation_rate: CVaR 约束激活率 (0-1)
        lambda_cvar: CVaR 影子价格
        budget_slack: CVaR 预算裕度
        var_value: VaR 值
        cvar_value: CVaR 值
        tail_scenario_count: 尾部场景数量
        is_binding: 约束是否活跃
    """
    activation_rate: float = 0.0
    lambda_cvar: float = 0.0
    budget_slack: float = 0.0
    var_value: float = 0.0
    cvar_value: float = 0.0
    tail_scenario_count: int = 0
    is_binding: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "activation_rate": self.activation_rate,
            "lambda_cvar": self.lambda_cvar,
            "budget_slack": self.budget_slack,
            "var_value": self.var_value,
            "cvar_value": self.cvar_value,
            "tail_scenario_count": self.tail_scenario_count,
            "is_binding": self.is_binding,
        }


@dataclass
class Year1ActionPlan:
    """
    第一年行动计划 (核心输出)
    
    Attributes:
        planning_horizon: 规划期间描述
        monthly_decisions: 12 个月的决策列表
        key_actions: 人类可读的关键行动摘要
        projected_profit: 预计利润 ($M)
        projected_wins: 预计胜场数
        confidence_interval: 利润 95% 置信区间
        cvar_activation_rate: CVaR 约束激活率（年度汇总）(T004)
        lambda_cvar: CVaR 影子价格（年度汇总）(T004)
        cvar_budget_slack: CVaR 预算裕度（年度汇总）(T004)
    """
    planning_horizon: str
    monthly_decisions: List[Decision]
    key_actions: List[str]
    projected_profit: float
    projected_wins: int
    confidence_interval: Tuple[float, float]
    
    # CVaR 诊断摘要 (T004)
    cvar_activation_rate: float = 0.0
    lambda_cvar: float = 0.0
    cvar_budget_slack: float = 0.0
    
    # 可选：详细分析
    monthly_profits: List[float] = field(default_factory=list)
    risk_metrics: Dict[str, float] = field(default_factory=dict)
    
    # 月度风险诊断 (T004)
    monthly_risk_diagnostics: List[Dict[str, float]] = field(default_factory=list)
    
    def to_markdown(self) -> str:
        """
        生成 Markdown 格式报告
        
        Returns:
            str: Markdown 格式的报告
        """
        lines = [
            f"# NYK-ADMS Year-1 Action Plan",
            f"",
            f"**规划期间**: {self.planning_horizon}",
            f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"",
            f"---",
            f"",
            f"## 执行摘要",
            f"",
            f"| 指标 | 预测值 |",
            f"|------|--------|",
            f"| 预计利润 | ${self.projected_profit:.2f}M |",
            f"| 预计胜场 | {self.projected_wins} 场 |",
            f"| 95% 置信区间 | [${self.confidence_interval[0]:.2f}M, ${self.confidence_interval[1]:.2f}M] |",
            f"",
            f"---",
            f"",
            f"## CVaR 风险诊断 (T004)",
            f"",
            f"| 指标 | 值 |",
            f"|------|-----|",
            f"| CVaR 约束激活率 | {self.cvar_activation_rate:.2%} |",
            f"| CVaR 影子价格 (λ_CVaR) | {self.lambda_cvar:.4f} |",
            f"| CVaR 预算裕度 | ${self.cvar_budget_slack:.2f}M |",
            f"",
            f"---",
            f"",
            f"## 关键行动",
            f"",
        ]
        
        for i, action in enumerate(self.key_actions, 1):
            lines.append(f"{i}. {action}")
        
        lines.extend([
            f"",
            f"---",
            f"",
            f"## 月度决策概览",
            f"",
            f"| 月份 | 票价乘数 | 赞助商数 | 明星引援 | 交易数 |",
            f"|------|----------|----------|----------|--------|",
        ])
        
        for i, decision in enumerate(self.monthly_decisions, 1):
            star = "是" if decision.acquisition.y_star else "否"
            lines.append(
                f"| {i} | {decision.ticketing.p_reg:.2f} | {decision.merch.n_spon} | {star} | {decision.trade.n_st} |"
            )
        
        lines.extend([
            f"",
            f"---",
            f"",
            f"## 风险分析",
            f"",
        ])
        
        if self.risk_metrics:
            for metric, value in self.risk_metrics.items():
                lines.append(f"- **{metric}**: {value:.4f}")
        else:
            lines.append("- CVaR 分析已纳入优化目标")
            lines.append("- 详细风险指标见附录")
        
        lines.extend([
            f"",
            f"---",
            f"",
            f"*本报告由 NYK-ADMS 决策引擎自动生成*",
        ])
        
        return "\n".join(lines)
    
    def to_json(self) -> str:
        """
        生成 JSON 格式 (机器可读)
        
        Returns:
            str: JSON 格式的报告
        """
        data = {
            "planning_horizon": self.planning_horizon,
            "generated_at": datetime.now().isoformat(),
            "summary": {
                "projected_profit": self.projected_profit,
                "projected_wins": self.projected_wins,
                "confidence_interval": {
                    "lower": self.confidence_interval[0],
                    "upper": self.confidence_interval[1],
                },
            },
            "risk_diagnostics": {
                "cvar_activation_rate": self.cvar_activation_rate,
                "lambda_cvar": self.lambda_cvar,
                "cvar_budget_slack": self.cvar_budget_slack,
            },
            "key_actions": self.key_actions,
            "monthly_decisions": [
                {
                    "month": i + 1,
                    "ticketing": {
                        "p_reg": d.ticketing.p_reg,
                        "d_sea": d.ticketing.d_sea,
                        "m_prem": d.ticketing.m_prem,
                    },
                    "merch": {
                        "p_merc": d.merch.p_merc,
                        "n_spon": d.merch.n_spon,
                        "r_stream": d.merch.r_stream,
                    },
                    "venue": {
                        "n_ads": d.venue.n_ads,
                        "b_maint": d.venue.b_maint,
                        "p_food": d.venue.p_food,
                    },
                    "acquisition": {
                        "y_star": d.acquisition.y_star,
                        "r_rookie": d.acquisition.r_rookie,
                    },
                    "trade": {
                        "n_st": d.trade.n_st,
                        "n_pick_keep": d.trade.n_pick_keep,
                        "n_pick_up": d.trade.n_pick_up,
                    },
                    "contract": {
                        "y_ext": d.contract.y_ext,
                        "n_min": d.contract.n_min,
                        "r_bonus": d.contract.r_bonus,
                    },
                }
                for i, d in enumerate(self.monthly_decisions)
            ],
            "risk_metrics": self.risk_metrics,
        }
        
        return json.dumps(data, indent=2, ensure_ascii=False)
    
    def save(self, filepath: str, format: str = "markdown") -> None:
        """
        保存报告到文件
        
        Args:
            filepath: 输出文件路径
            format: 格式 ("markdown" 或 "json")
        """
        if format == "json":
            content = self.to_json()
        else:
            content = self.to_markdown()
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)


def format_report(
    results: List[SolverResult],
    title: str = "NYK-ADMS 优化报告",
) -> str:
    """
    格式化求解结果报告
    
    Args:
        results: 求解结果列表
        title: 报告标题
        
    Returns:
        str: 格式化的报告
    """
    lines = [
        f"# {title}",
        f"",
        f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"**优化期数**: {len(results)}",
        f"",
        f"---",
        f"",
        f"## 求解统计",
        f"",
    ]
    
    n_optimal = sum(1 for r in results if r.status.name == "OPTIMAL")
    n_feasible = sum(1 for r in results if r.status.name in ["OPTIMAL", "FEASIBLE"])
    total_time = sum(r.solve_time for r in results)
    total_profit = sum(r.expected_profit for r in results if r.is_feasible)
    
    lines.extend([
        f"| 指标 | 值 |",
        f"|------|-----|",
        f"| 最优解数量 | {n_optimal}/{len(results)} |",
        f"| 可行解数量 | {n_feasible}/{len(results)} |",
        f"| 总求解时间 | {total_time:.2f} 秒 |",
        f"| 累计期望利润 | ${total_profit:.2f}M |",
        f"",
        f"---",
        f"",
        f"## 月度详情",
        f"",
        f"| 月份 | 状态 | 目标值 | E[Profit] | CVaR | 迭代 |",
        f"|------|------|--------|-----------|------|------|",
    ])
    
    for r in results:
        status_icon = "✓" if r.status.name == "OPTIMAL" else "○" if r.is_feasible else "✗"
        lines.append(
            f"| {r.t} | {status_icon} | {r.objective_value:.2f} | "
            f"{r.expected_profit:.2f} | {r.cvar_profit:.2f} | {r.iterations} |"
        )
    
    lines.extend([
        f"",
        f"---",
        f"",
        f"*报告由 NYK-ADMS 决策引擎生成*",
    ])
    
    return "\n".join(lines)


def format_constraint_report(
    violations: Dict[str, float],
) -> str:
    """
    格式化约束检查报告
    
    Args:
        violations: 约束违反量字典
        
    Returns:
        str: 格式化的报告
    """
    lines = [
        "## 约束检查报告",
        "",
        "| 约束 | 违反量 | 状态 |",
        "|------|--------|------|",
    ]
    
    for name, violation in sorted(violations.items()):
        if name == "cvar":
            status = "参考"
            lines.append(f"| {name} | {violation:.4f} | {status} |")
        elif violation <= 1e-6:
            status = "✓ 满足"
            lines.append(f"| {name} | {violation:.4f} | {status} |")
        else:
            status = "✗ 违反"
            lines.append(f"| {name} | {violation:.4f} | {status} |")
    
    return "\n".join(lines)
