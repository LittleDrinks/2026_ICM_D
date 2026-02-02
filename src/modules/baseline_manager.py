"""
Task 5: 基线管理器

论文章节: T5.tex - Baseline Comparison Strategy
- 计算无伤病健康基线 (no-injury baseline)
- 计算当前状态基线 (current-state baseline)
- 支持双基线比较分析
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any, Tuple
import numpy as np

from .injury_analysis import InjuryAnalysisConfig


@dataclass
class BaselineResult:
    """
    基线计算结果
    
    Attributes:
        baseline_type: 基线类型 ("no_injury" 或 "current_state")
        monthly_decisions: 月度决策向量列表
        monthly_revenues: 月度收入列表
        monthly_win_probs: 月度胜率列表
        total_revenue: 总收入
        expected_profit: 期望利润
    """
    baseline_type: str
    monthly_decisions: List[Any] = field(default_factory=list)
    monthly_revenues: List[float] = field(default_factory=list)
    monthly_win_probs: List[float] = field(default_factory=list)
    total_revenue: float = 0.0
    expected_profit: float = 0.0
    
    # 元数据
    computation_time_sec: float = 0.0
    horizon_months: int = 12


@dataclass
class DualBaselineComparison:
    """
    双基线比较结果
    
    T5.tex 要求:
    1. no_injury vs injury: 量化绝对影响
    2. current_state vs injury: 量化相对运营调整
    
    Attributes:
        no_injury_baseline: 无伤病健康基线
        current_state_baseline: 当前状态基线
        injury_result: 伤病场景结果
    """
    no_injury_baseline: BaselineResult
    current_state_baseline: BaselineResult
    injury_result: BaselineResult
    
    @property
    def absolute_revenue_impact(self) -> float:
        """绝对收入影响: injury - no_injury"""
        return self.injury_result.total_revenue - self.no_injury_baseline.total_revenue
    
    @property
    def absolute_revenue_impact_pct(self) -> float:
        """绝对收入影响百分比"""
        if self.no_injury_baseline.total_revenue == 0:
            return 0.0
        return self.absolute_revenue_impact / self.no_injury_baseline.total_revenue * 100
    
    @property
    def relative_revenue_impact(self) -> float:
        """相对收入影响: injury - current_state"""
        return self.injury_result.total_revenue - self.current_state_baseline.total_revenue
    
    @property
    def relative_revenue_impact_pct(self) -> float:
        """相对收入影响百分比"""
        if self.current_state_baseline.total_revenue == 0:
            return 0.0
        return self.relative_revenue_impact / self.current_state_baseline.total_revenue * 100


class BaselineManager:
    """
    基线计算管理器
    
    负责计算和管理两种基线:
    1. no-injury healthy baseline: 所有球员健康状态下的优化结果
    2. current running state baseline: 继续当前决策时的预期结果
    
    T5.tex: 双基线比较支持绝对影响和相对调整评估
    """
    
    def __init__(
        self,
        engine: Optional[Any] = None,
        config: Optional[InjuryAnalysisConfig] = None,
    ):
        """
        初始化基线管理器
        
        Args:
            engine: NYK-ADMS 优化引擎实例
            config: 伤病分析配置
        """
        self.engine = engine
        self.config = config or InjuryAnalysisConfig()
        self._cache: Dict[str, BaselineResult] = {}
    
    def compute_no_injury_baseline(
        self,
        initial_state: Any,
        horizon_months: int = 12,
        use_cache: bool = True,
    ) -> BaselineResult:
        """
        计算无伤病健康基线
        
        所有球员保持健康状态，重新求解优化问题
        
        Args:
            initial_state: 初始状态
            horizon_months: 规划时域长度（月）
            use_cache: 是否使用缓存
            
        Returns:
            BaselineResult: 无伤病基线结果
        """
        cache_key = f"no_injury_{horizon_months}"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]
        
        import time
        start_time = time.time()
        
        result = BaselineResult(
            baseline_type="no_injury",
            horizon_months=horizon_months,
        )
        
        if self.engine is not None:
            # 运行优化引擎获取健康基线
            try:
                solver_results = self.engine.run_horizon(
                    initial_state=initial_state,
                    n_months=horizon_months,
                    reoptimize_w=True,
                )
                
                result.monthly_decisions = [
                    r.decision for r in solver_results if r.is_feasible
                ]
                result.monthly_revenues = [
                    r.expected_profit for r in solver_results if r.is_feasible
                ]
                result.total_revenue = sum(result.monthly_revenues)
                result.expected_profit = result.total_revenue
                
            except Exception as e:
                # 如果引擎调用失败，返回空结果
                result.monthly_revenues = [0.0] * horizon_months
                result.total_revenue = 0.0
        else:
            # 无引擎时使用占位值
            result.monthly_revenues = [0.0] * horizon_months
            result.total_revenue = 0.0
        
        result.computation_time_sec = time.time() - start_time
        
        if use_cache:
            self._cache[cache_key] = result
        
        return result
    
    def compute_current_state_baseline(
        self,
        initial_state: Any,
        current_decisions: Optional[List[Any]] = None,
        horizon_months: int = 12,
    ) -> BaselineResult:
        """
        计算当前状态基线
        
        冻结当前月度决策，计算如果应用伤病时的收入预期
        
        Args:
            initial_state: 初始状态
            current_decisions: 当前决策列表（如果为空则假设继续现有策略）
            horizon_months: 规划时域长度（月）
            
        Returns:
            BaselineResult: 当前状态基线结果
        """
        import time
        start_time = time.time()
        
        result = BaselineResult(
            baseline_type="current_state",
            horizon_months=horizon_months,
        )
        
        if self.engine is not None and current_decisions is not None:
            # 使用提供的决策序列计算预期结果
            result.monthly_decisions = current_decisions[:horizon_months]
            # TODO: 实现决策模拟逻辑
        
        result.computation_time_sec = time.time() - start_time
        
        return result
    
    def compute_dual_baseline_comparison(
        self,
        initial_state: Any,
        injury_result: BaselineResult,
        horizon_months: int = 12,
    ) -> DualBaselineComparison:
        """
        计算双基线比较
        
        同时计算两种基线并与伤病结果比较
        
        Args:
            initial_state: 初始状态
            injury_result: 伤病场景优化结果
            horizon_months: 规划时域长度
            
        Returns:
            DualBaselineComparison: 双基线比较结果
        """
        no_injury = self.compute_no_injury_baseline(
            initial_state=initial_state,
            horizon_months=horizon_months,
        )
        
        current_state = self.compute_current_state_baseline(
            initial_state=initial_state,
            horizon_months=horizon_months,
        )
        
        return DualBaselineComparison(
            no_injury_baseline=no_injury,
            current_state_baseline=current_state,
            injury_result=injury_result,
        )
    
    def clear_cache(self) -> None:
        """清除缓存"""
        self._cache.clear()
