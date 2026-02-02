"""
Task 5: 伤病分析引擎

论文章节: T5.tex - InjuryAnalysisEngine
协调伤病分析流程:
1. 计算无伤病健康基线
2. 应用伤病状态更新
3. 重新求解优化问题
4. 生成分层输出报告
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any, Tuple
import time

from src.scenarios.injury import InjuryScenario, InjurySeverity, LIGHT_INJURY
from src.scenarios.adjustments import (
    PlayerInjuryState,
    apply_all_injury_adjustments,
    InjuryAdjustmentResult,
)


@dataclass
class InjuryAnalysisConfig:
    """
    伤病分析引擎配置
    
    Attributes:
        default_horizon_months: 默认规划时域
        verbose: 是否输出详细日志
        use_dual_baseline: 是否使用双基线比较
        cache_baselines: 是否缓存基线结果
    """
    default_horizon_months: int = 12
    verbose: bool = True
    use_dual_baseline: bool = True
    cache_baselines: bool = True


@dataclass
class InjuryAnalysisInput:
    """
    伤病分析输入
    
    T5.tex: 用户选择受伤球员、严重程度、起始月份
    
    Attributes:
        player_id: 受伤球员 ID
        player_name: 球员名称（用于报告）
        severity: 伤病严重程度
        onset_month: 伤病起始月份 (0 = 当前月)
        initial_state: 初始状态（从 Task 1 获取）
    """
    player_id: str
    player_name: str = ""
    severity: InjurySeverity = InjurySeverity.LIGHT
    onset_month: int = 0  # 0 = 当前月
    initial_state: Optional[Any] = None
    
    # 球员基线数据
    original_pps: float = 0.0
    original_pot: float = 0.0
    contribution_weight: float = 0.0
    
    def to_player_state(self) -> PlayerInjuryState:
        """转换为 PlayerInjuryState"""
        return PlayerInjuryState(
            player_id=self.player_id,
            original_pps=self.original_pps,
            original_pot=self.original_pot,
            contribution_weight=self.contribution_weight,
        )


@dataclass
class InjuryAnalysisOutput:
    """
    伤病分析输出
    
    Attributes:
        scenario: 应用的伤病场景
        adjustment_result: 调整计算结果
        executive_summary: 管理层摘要
        technical_detail: 技术细节
        dual_baseline: 双基线比较（如果启用）
        computation_time_sec: 计算耗时
    """
    scenario: InjuryScenario
    adjustment_result: Optional[InjuryAdjustmentResult] = None
    executive_summary: Optional[Any] = None
    technical_detail: Optional[Any] = None
    dual_baseline: Optional[Any] = None
    computation_time_sec: float = 0.0
    
    # 优化结果
    optimized_decisions: List[Any] = field(default_factory=list)
    monthly_revenues: List[float] = field(default_factory=list)
    total_revenue: float = 0.0


class InjuryAnalysisEngine:
    """
    伤病分析引擎主类
    
    T5.tex: 协调无伤病基线计算 → 伤病场景应用 → 决策比较
    
    使用方法:
    1. 创建引擎: engine = InjuryAnalysisEngine(adms_engine)
    2. 配置输入: input = InjuryAnalysisInput(player_id="...", severity=LIGHT)
    3. 运行分析: output = engine.analyze(input)
    4. 获取报告: report = output.executive_summary
    """
    
    def __init__(
        self,
        adms_engine: Optional[Any] = None,
        config: Optional[InjuryAnalysisConfig] = None,
    ):
        """
        初始化伤病分析引擎
        
        Args:
            adms_engine: NYK-ADMS 优化引擎实例 (可选)
            config: 引擎配置
        """
        self.adms_engine = adms_engine
        self.config = config or InjuryAnalysisConfig()
        
        # 延迟导入以避免循环依赖
        self._baseline_manager = None
        self._output_formatter = None
    
    @property
    def baseline_manager(self):
        """延迟加载基线管理器"""
        if self._baseline_manager is None:
            from .baseline_manager import BaselineManager
            self._baseline_manager = BaselineManager(
                engine=self.adms_engine,
                config=self.config,
            )
        return self._baseline_manager
    
    @property
    def output_formatter(self):
        """延迟加载输出格式化器"""
        if self._output_formatter is None:
            from .output_formatter import OutputFormatter
            self._output_formatter = OutputFormatter()
        return self._output_formatter
    
    def analyze(
        self,
        input_data: InjuryAnalysisInput,
    ) -> InjuryAnalysisOutput:
        """
        执行伤病分析
        
        流程:
        1. 获取或计算无伤病健康基线
        2. 应用伤病状态调整
        3. 重新求解优化问题
        4. 生成输出报告
        
        Args:
            input_data: 分析输入
            
        Returns:
            InjuryAnalysisOutput: 分析结果
        """
        start_time = time.time()
        
        if self.config.verbose:
            print(f"[InjuryAnalysis] 开始分析: 球员={input_data.player_id}, "
                  f"严重程度={input_data.severity.value}")
        
        # 创建伤病场景
        scenario = InjuryScenario.from_severity(input_data.severity)
        
        # 初始化输出
        output = InjuryAnalysisOutput(scenario=scenario)
        
        # Step 1: 应用伤病调整（轻伤场景完整实现）
        if input_data.severity == InjurySeverity.LIGHT:
            output = self._analyze_light_injury(input_data, scenario, output)
        else:
            # Phase 2+: 中度和重度伤病
            output = self._analyze_deferred_scenario(input_data, scenario, output)
        
        output.computation_time_sec = time.time() - start_time
        
        if self.config.verbose:
            print(f"[InjuryAnalysis] 完成: 耗时={output.computation_time_sec:.2f}s, "
                  f"收入影响={output.total_revenue:.2f}M")
        
        return output
    
    def _analyze_light_injury(
        self,
        input_data: InjuryAnalysisInput,
        scenario: InjuryScenario,
        output: InjuryAnalysisOutput,
    ) -> InjuryAnalysisOutput:
        """
        分析轻伤场景 (P1 优先级, MVP)
        
        完整实现轻伤分析流程
        """
        player_state = input_data.to_player_state()
        
        # 使用占位数据进行调整计算
        # TODO: 从 initial_state 获取实际数据
        base_team_strength = 100.0
        base_win_prob = 0.5
        base_ticket_revenue = 50.0
        base_star_revenue = 20.0
        baseline_revenue = 30.0
        
        # 应用所有伤病调整
        adjustment = apply_all_injury_adjustments(
            player_state=player_state,
            scenario=scenario,
            base_team_strength=base_team_strength,
            base_win_prob=base_win_prob,
            base_ticket_revenue=base_ticket_revenue,
            base_star_revenue=base_star_revenue,
            baseline_revenue=baseline_revenue,
        )
        
        output.adjustment_result = adjustment
        output.total_revenue = adjustment.adjusted_total_revenue
        
        # 生成输出报告
        output.executive_summary = self.output_formatter.render_executive_summary(
            scenario=scenario,
            injured_player_name=input_data.player_name or input_data.player_id,
            revenue_impact_pct=adjustment.revenue_change_pct,
            win_prob_impact=(adjustment.adjusted_win_prob - base_win_prob) / base_win_prob * 100,
            baseline_revenue=adjustment.baseline_total_revenue,
            adjusted_revenue=adjustment.adjusted_total_revenue,
        )
        
        output.technical_detail = self.output_formatter.render_technical_detail(
            scenario=scenario,
            monthly_decisions=[],  # TODO: 从优化结果填充
            monthly_revenues=[output.total_revenue],
            monthly_win_probs=[adjustment.adjusted_win_prob],
            baseline_comparison={
                "baseline_revenue": adjustment.baseline_total_revenue,
                "injury_revenue": adjustment.adjusted_total_revenue,
                "revenue_change_pct": adjustment.revenue_change_pct,
            },
        )
        
        return output
    
    def _analyze_deferred_scenario(
        self,
        input_data: InjuryAnalysisInput,
        scenario: InjuryScenario,
        output: InjuryAnalysisOutput,
    ) -> InjuryAnalysisOutput:
        """
        延迟场景分析 (中度/重度伤病)
        
        Phase 2+ TODO: 实现完整逻辑
        """
        # 返回带有 NotImplementedError 信息的输出
        output.executive_summary = {
            "error": "NotImplemented",
            "message": f"场景 {scenario.severity.value} 延迟到 Phase 2+ 实现",
            "phase": "Phase 2+",
        }
        
        if self.config.verbose:
            print(f"[InjuryAnalysis] 警告: {scenario.severity.value} 场景延迟到 Phase 2+")
        
        return output
    
    def analyze_all_scenarios(
        self,
        player_id: str,
        player_name: str = "",
        initial_state: Optional[Any] = None,
        original_pps: float = 0.0,
        original_pot: float = 0.0,
        contribution_weight: float = 0.0,
    ) -> Dict[InjurySeverity, InjuryAnalysisOutput]:
        """
        分析所有三种伤病场景
        
        Args:
            player_id: 球员 ID
            player_name: 球员名称
            initial_state: 初始状态
            original_pps: 原始 PPS
            original_pot: 原始潜力值
            contribution_weight: 贡献权重
            
        Returns:
            Dict: 按严重程度索引的分析结果
        """
        results = {}
        
        for severity in InjurySeverity:
            input_data = InjuryAnalysisInput(
                player_id=player_id,
                player_name=player_name,
                severity=severity,
                initial_state=initial_state,
                original_pps=original_pps,
                original_pot=original_pot,
                contribution_weight=contribution_weight,
            )
            results[severity] = self.analyze(input_data)
        
        return results
