"""
输出格式化: Year-1 Action Plan 和报告生成

论文章节: Section 7 (Output)
Task: T004, T011 - 扩展输出诊断字段
Task: T005 - 添加 StrategyReport 容器和 JSON 模式
"""

from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Dict, Any, Union
from pathlib import Path
import json
from datetime import datetime
import importlib

from src.core.types import Decision
from src.solver.objective import SolverResult


# ============================================================================
# T005: StrategyReport 容器和 JSON 模式
# ============================================================================

@dataclass
class PlayerRanking:
    """球员排名项 (T005)"""
    player_id: str
    name: str
    position: str
    pps: float
    expected_minutes: float
    salary_m: float
    value_score: float  # pps / salary_m 的归一化值
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "player_id": self.player_id,
            "name": self.name,
            "position": self.position,
            "pps": self.pps,
            "expected_minutes": self.expected_minutes,
            "salary_m": self.salary_m,
            "value_score": self.value_score,
        }


@dataclass
class RosterChange:
    """阵容变更项 (T005)"""
    change_type: str  # 'trade_out', 'trade_in', 'extension', 'waive', 'sign'
    player_id: str
    player_name: str
    reason: str
    financial_impact_m: float  # 财务影响 (正数=花费，负数=节省)
    timestamp: int  # 发生时期
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "change_type": self.change_type,
            "player_id": self.player_id,
            "player_name": self.player_name,
            "reason": self.reason,
            "financial_impact_m": self.financial_impact_m,
            "timestamp": self.timestamp,
        }


@dataclass
class FinancialImpact:
    """财务影响摘要 (T005)"""
    profit_delta: float
    cap_usage: float
    luxury_tax_risk: float
    dead_money: float
    total_salary: float
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "profit_delta": self.profit_delta,
            "cap_usage": self.cap_usage,
            "luxury_tax_risk": self.luxury_tax_risk,
            "dead_money": self.dead_money,
            "total_salary": self.total_salary,
        }


@dataclass
class CompetitivenessImpact:
    """竞争力影响摘要 (T005)"""
    wins_delta: float
    s_sat_delta: float
    team_strength_delta: float
    chemistry_impact: float
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "wins_delta": self.wins_delta,
            "s_sat_delta": self.s_sat_delta,
            "team_strength_delta": self.team_strength_delta,
            "chemistry_impact": self.chemistry_impact,
        }

# @var: StrategyReport (dataclass) - 获取策略输出容器
@dataclass
class StrategyReport:
    """
    策略报告容器 (T005)
    
    包含决策引擎输出的完整结果：
    - 决策变量 (y_star, n_st, y_ext 等)
    - 球员排名
    - 阵容变更
    - 财务影响
    - 竞争力影响
    """
    decisions: Decision
    player_rankings: List[PlayerRanking] = field(default_factory=list)
    roster_changes: Dict[str, List[RosterChange]] = field(default_factory=dict)
    financial_impact: Dict[str, float] = field(default_factory=dict)
    competitiveness_impact: Dict[str, float] = field(default_factory=dict)
    generated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    solver_status: str = "OPTIMAL"
    objective_value: float = 0.0
    
    @classmethod
    def from_result(
        cls,
        result: 'AcquisitionEngineResult',
    ) -> 'StrategyReport':
        """
        从引擎结果构建报告 (T005)
        
        Args:
            result: AcquisitionEngineResult 引擎结果
            
        Returns:
            StrategyReport: 策略报告
        """
        # 构建球员排名
        player_rankings = []
        if hasattr(result, 'player_rankings') and result.player_rankings:
            for pr in result.player_rankings:
                player_rankings.append(PlayerRanking(
                    player_id=pr.get('player_id', ''),
                    name=pr.get('name', ''),
                    position=pr.get('position', ''),
                    pps=pr.get('pps', 0.0),
                    expected_minutes=pr.get('expected_minutes', 0.0),
                    salary_m=pr.get('salary_m', 0.0),
                    value_score=pr.get('value_score', 0.0),
                ))
        
        # 构建阵容变更
        roster_changes = {
            "trades_out": [],
            "trades_in": [],
            "extensions": [],
            "waives": [],
            "signings": [],
        }
        if hasattr(result, 'roster_changes') and result.roster_changes:
            for change in result.roster_changes:
                rc = RosterChange(
                    change_type=change.get('change_type', 'unknown'),
                    player_id=change.get('player_id', ''),
                    player_name=change.get('player_name', ''),
                    reason=change.get('reason', ''),
                    financial_impact_m=change.get('financial_impact_m', 0.0),
                    timestamp=change.get('timestamp', 0),
                )
                key = f"{rc.change_type}s" if not rc.change_type.endswith('s') else rc.change_type
                if key in roster_changes:
                    roster_changes[key].append(rc)
        
        # 财务影响
        financial_impact = {
            "profit_delta": getattr(result, 'profit_delta', 0.0),
            "cap_usage": getattr(result, 'cap_usage', 0.0),
            "luxury_tax_risk": getattr(result, 'luxury_tax_risk', 0.0),
            "dead_money": getattr(result, 'dead_money', 0.0),
            "total_salary": getattr(result, 'total_salary', 0.0),
        }
        
        # 竞争力影响
        competitiveness_impact = {
            "wins_delta": getattr(result, 'wins_delta', 0.0),
            "s_sat_delta": getattr(result, 's_sat_delta', 0.0),
            "team_strength_delta": getattr(result, 'team_strength_delta', 0.0),
            "chemistry_impact": getattr(result, 'chemistry_impact', 0.0),
        }
        
        return cls(
            decisions=result.decision,
            player_rankings=player_rankings,
            roster_changes=roster_changes,
            financial_impact=financial_impact,
            competitiveness_impact=competitiveness_impact,
            solver_status=getattr(result, 'status', 'OPTIMAL'),
            objective_value=getattr(result, 'objective_value', 0.0),
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 (T005)"""
        return {
            "generated_at": self.generated_at,
            "solver_status": self.solver_status,
            "objective_value": self.objective_value,
            "decisions": self.decisions.to_dict(),
            "player_rankings": [pr.to_dict() for pr in self.player_rankings],
            "roster_changes": {
                k: [rc.to_dict() if hasattr(rc, 'to_dict') else rc for rc in v]
                for k, v in self.roster_changes.items()
            },
            "financial_impact": self.financial_impact,
            "competitiveness_impact": self.competitiveness_impact,
        }
    
    def to_json(self, indent: int = 2) -> str:
        """转换为 JSON 字符串 (T005)"""
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)

# @var: StrategyReport.save (function) - 报告持久化入口
def save_strategy_report(
    report: StrategyReport,
    filepath: Union[str, Path],
    format: str = "json",
) -> None:
    """
    保存策略报告 (T005)
    
    Args:
        report: 策略报告
        filepath: 输出文件路径
        format: 输出格式 ('json' 或 'html')
    """
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)
    
    if format == "json":
        content = report.to_json()
    elif format == "html":
        content = _render_html_report(report)
    else:
        raise ValueError(f"不支持的格式: {format}")
    
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)

# @var: StrategyReport_HTML (str) - HTML 报告模板渲染结果
def _render_html_report(report: StrategyReport) -> str:
    """渲染 HTML 报告 (T025 - 连接 HTML 报告生成)"""
    # 动态导入以避免循环依赖
    report_module = importlib.import_module('src.engine.report')
    render_html_report = report_module.render_html_report
    
    # 使用临时路径生成 HTML 并返回内容
    import tempfile
    with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False, encoding='utf-8') as tmp:
        tmp_path = Path(tmp.name)
    
    try:
        render_html_report(report, tmp_path)
        return tmp_path.read_text(encoding='utf-8')
    finally:
        if tmp_path.exists():
            tmp_path.unlink()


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

# @var: StrategyReportMarkdown (str) - Markdown 报告内容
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

# @var: ConstraintDiagnosticsMarkdown (str) - 约束诊断报表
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
