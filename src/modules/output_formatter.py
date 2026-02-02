"""
Task 5: 输出格式化器

论文章节: T5.tex - Output Format Requirements
- Executive Summary: 管理层可读的关键影响和建议
- Technical Detail: 完整优化决策向量和收入概况
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from enum import Enum
import json

from src.scenarios.injury import InjuryScenario


class OutputLevel(Enum):
    """输出详细程度级别"""
    EXECUTIVE = "executive"    # 管理层摘要
    TECHNICAL = "technical"    # 技术细节
    FULL = "full"             # 完整报告


@dataclass
class ExecutiveSummary:
    """
    管理层摘要
    
    T5.tex 要求: 关键收入影响、决策建议，使用商业语言
    
    Attributes:
        scenario_name: 场景名称
        injured_player: 受伤球员名称
        recovery_period: 恢复期描述
        revenue_impact_summary: 收入影响摘要
        revenue_impact_pct: 收入影响百分比
        win_prob_impact: 胜率影响
        key_recommendations: 关键建议列表
        action_items: 行动项
    """
    scenario_name: str
    injured_player: str
    recovery_period: str
    revenue_impact_summary: str
    revenue_impact_pct: float
    win_prob_impact: float
    key_recommendations: List[str] = field(default_factory=list)
    action_items: List[str] = field(default_factory=list)
    
    def to_text(self) -> str:
        """生成文本格式的摘要"""
        lines = [
            f"=== 伤病影响分析: {self.scenario_name} ===",
            "",
            f"受伤球员: {self.injured_player}",
            f"恢复期: {self.recovery_period}",
            "",
            "【收入影响】",
            f"{self.revenue_impact_summary}",
            f"收入变化: {self.revenue_impact_pct:+.1f}%",
            f"胜率变化: {self.win_prob_impact:+.1f}%",
            "",
            "【建议】",
        ]
        for i, rec in enumerate(self.key_recommendations, 1):
            lines.append(f"  {i}. {rec}")
        
        if self.action_items:
            lines.append("")
            lines.append("【行动项】")
            for item in self.action_items:
                lines.append(f"  - {item}")
        
        return "\n".join(lines)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "scenario_name": self.scenario_name,
            "injured_player": self.injured_player,
            "recovery_period": self.recovery_period,
            "revenue_impact_summary": self.revenue_impact_summary,
            "revenue_impact_pct": self.revenue_impact_pct,
            "win_prob_impact": self.win_prob_impact,
            "key_recommendations": self.key_recommendations,
            "action_items": self.action_items,
        }


@dataclass
class TechnicalDetail:
    """
    技术细节
    
    T5.tex 要求: 完整决策向量 x_t*(delta)，收入概况，基线比较指标
    
    Attributes:
        scenario: 伤病场景
        monthly_decisions: 月度决策向量
        monthly_revenues: 月度收入
        monthly_win_probs: 月度胜率
        baseline_comparison: 基线比较指标
        optimization_metadata: 优化元数据
    """
    scenario: InjuryScenario
    monthly_decisions: List[Dict[str, Any]] = field(default_factory=list)
    monthly_revenues: List[float] = field(default_factory=list)
    monthly_win_probs: List[float] = field(default_factory=list)
    baseline_comparison: Dict[str, float] = field(default_factory=dict)
    optimization_metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_json(self, indent: int = 2) -> str:
        """生成 JSON 格式的技术细节"""
        data = {
            "scenario": {
                "severity": self.scenario.severity.value,
                "delta": self.scenario.delta,
                "phi_PPS": self.scenario.phi_PPS,
                "phi_Pot": self.scenario.phi_Pot,
                "recovery_months": self.scenario.recovery_months,
            },
            "monthly_decisions": self.monthly_decisions,
            "monthly_revenues": self.monthly_revenues,
            "monthly_win_probs": self.monthly_win_probs,
            "baseline_comparison": self.baseline_comparison,
            "optimization_metadata": self.optimization_metadata,
        }
        return json.dumps(data, indent=indent, ensure_ascii=False)
    
    def to_table(self) -> str:
        """生成表格格式的月度数据"""
        lines = [
            "月份 | 收入($M) | 胜率 | 决策摘要",
            "-----|---------|------|--------",
        ]
        for i, (rev, wp) in enumerate(zip(self.monthly_revenues, self.monthly_win_probs), 1):
            decision_summary = "N/A"
            if i <= len(self.monthly_decisions) and self.monthly_decisions[i-1]:
                decision_summary = str(self.monthly_decisions[i-1])[:30] + "..."
            lines.append(f"  {i:2} | {rev:7.2f} | {wp:.3f} | {decision_summary}")
        return "\n".join(lines)


@dataclass
class InjuryAnalysisReport:
    """
    完整伤病分析报告
    
    包含管理层摘要和技术细节两层
    """
    executive_summary: ExecutiveSummary
    technical_detail: TechnicalDetail
    
    def render(self, level: OutputLevel = OutputLevel.FULL) -> str:
        """
        渲染报告
        
        Args:
            level: 输出级别
            
        Returns:
            str: 格式化的报告
        """
        if level == OutputLevel.EXECUTIVE:
            return self.executive_summary.to_text()
        elif level == OutputLevel.TECHNICAL:
            return self.technical_detail.to_json()
        else:  # FULL
            return "\n\n".join([
                self.executive_summary.to_text(),
                "=== 技术细节 ===",
                self.technical_detail.to_table(),
            ])


class OutputFormatter:
    """
    输出格式化器
    
    负责生成分层输出:
    - render_executive_summary: 管理层摘要
    - render_technical_detail: 技术细节
    - format_comparison: 基线比较格式化
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化格式化器
        
        Args:
            config: 可选配置参数
        """
        self.config = config or {}
    
    def render_executive_summary(
        self,
        scenario: InjuryScenario,
        injured_player_name: str,
        revenue_impact_pct: float,
        win_prob_impact: float,
        baseline_revenue: float,
        adjusted_revenue: float,
    ) -> ExecutiveSummary:
        """
        生成管理层摘要 (T5.tex Executive Summary)
        
        Args:
            scenario: 伤病场景
            injured_player_name: 受伤球员名称
            revenue_impact_pct: 收入影响百分比
            win_prob_impact: 胜率影响百分比
            baseline_revenue: 基线收入
            adjusted_revenue: 调整后收入
            
        Returns:
            ExecutiveSummary: 管理层摘要对象
        """
        # 生成场景名称
        scenario_names = {
            "light": "轻伤场景",
            "moderate": "中度伤病场景",
            "severe": "重度伤病场景",
        }
        scenario_name = scenario_names.get(scenario.severity.value, "未知场景")
        
        # 生成恢复期描述
        recovery_period = f"{scenario.recovery_months} 个月"
        
        # 生成收入影响摘要
        revenue_change = adjusted_revenue - baseline_revenue
        if revenue_change < 0:
            impact_desc = f"预计损失 ${abs(revenue_change):.1f}M"
        else:
            impact_desc = f"预计增加 ${revenue_change:.1f}M"
        
        # 生成建议
        recommendations = self._generate_recommendations(
            scenario=scenario,
            revenue_impact_pct=revenue_impact_pct,
        )
        
        # 生成行动项
        action_items = self._generate_action_items(scenario)
        
        return ExecutiveSummary(
            scenario_name=scenario_name,
            injured_player=injured_player_name,
            recovery_period=recovery_period,
            revenue_impact_summary=impact_desc,
            revenue_impact_pct=revenue_impact_pct,
            win_prob_impact=win_prob_impact,
            key_recommendations=recommendations,
            action_items=action_items,
        )
    
    def render_technical_detail(
        self,
        scenario: InjuryScenario,
        monthly_decisions: List[Any],
        monthly_revenues: List[float],
        monthly_win_probs: List[float],
        baseline_comparison: Optional[Dict[str, float]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> TechnicalDetail:
        """
        生成技术细节 (T5.tex Technical Detail)
        
        Args:
            scenario: 伤病场景
            monthly_decisions: 月度决策列表
            monthly_revenues: 月度收入列表
            monthly_win_probs: 月度胜率列表
            baseline_comparison: 基线比较指标
            metadata: 优化元数据
            
        Returns:
            TechnicalDetail: 技术细节对象
        """
        # 将决策转换为可序列化格式
        serialized_decisions = []
        for d in monthly_decisions:
            if hasattr(d, '__dict__'):
                serialized_decisions.append(str(d))
            else:
                serialized_decisions.append(d)
        
        return TechnicalDetail(
            scenario=scenario,
            monthly_decisions=serialized_decisions,
            monthly_revenues=monthly_revenues,
            monthly_win_probs=monthly_win_probs,
            baseline_comparison=baseline_comparison or {},
            optimization_metadata=metadata or {},
        )
    
    def format_comparison(
        self,
        no_injury_revenue: float,
        current_state_revenue: float,
        injury_revenue: float,
    ) -> Dict[str, Any]:
        """
        格式化基线比较
        
        Args:
            no_injury_revenue: 无伤病基线收入
            current_state_revenue: 当前状态基线收入
            injury_revenue: 伤病场景收入
            
        Returns:
            Dict: 格式化的比较数据
        """
        return {
            "absolute_impact": {
                "baseline": no_injury_revenue,
                "injury": injury_revenue,
                "difference": injury_revenue - no_injury_revenue,
                "percentage": (
                    (injury_revenue - no_injury_revenue) / no_injury_revenue * 100
                    if no_injury_revenue > 0 else 0
                ),
            },
            "relative_impact": {
                "baseline": current_state_revenue,
                "injury": injury_revenue,
                "difference": injury_revenue - current_state_revenue,
                "percentage": (
                    (injury_revenue - current_state_revenue) / current_state_revenue * 100
                    if current_state_revenue > 0 else 0
                ),
            },
        }
    
    def _generate_recommendations(
        self,
        scenario: InjuryScenario,
        revenue_impact_pct: float,
    ) -> List[str]:
        """生成场景特定建议"""
        recommendations = []
        
        if scenario.severity.value == "light":
            recommendations.append("维持当前运营策略，轻伤影响有限")
            if revenue_impact_pct < -5:
                recommendations.append("考虑临时调整票价策略以弥补收入损失")
        elif scenario.severity.value == "moderate":
            recommendations.append("建议重新评估季度财务预期")
            recommendations.append("考虑短期替补方案减少胜率损失")
        else:  # severe
            recommendations.append("启动危机响应预案")
            recommendations.append("全面评估赛季目标和财务计划")
            recommendations.append("考虑长期阵容重建策略")
        
        return recommendations
    
    def _generate_action_items(self, scenario: InjuryScenario) -> List[str]:
        """生成场景特定行动项"""
        items = []
        
        if scenario.recovery_months >= 3:
            items.append("更新财务预测模型")
            items.append("与医疗团队确认恢复时间表")
        
        if scenario.star_revenue_multiplier < 1.0:
            items.append("评估替代营销方案以维持赞助收入")
        
        return items
