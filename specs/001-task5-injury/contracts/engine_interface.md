# InjuryAnalysisEngine Orchestration Interface

**Version**: 1.0  
**Date**: 2026-02-02  
**Module**: `src/modules/injury_analysis.py`

## Overview

InjuryAnalysisEngine 是 Task 5 伤病影响分析的主协调引擎。它协调以下流程:

1. 计算无伤病健康基线
2. 应用伤病状态更新
3. (可选) 重新求解优化问题
4. 生成分层输出报告

## Public Interface

### Constructor

```python
class InjuryAnalysisEngine:
    def __init__(
        self,
        adms_engine: Optional[NYKADMSEngine] = None,
        config: Optional[InjuryAnalysisConfig] = None,
    ) -> None:
        """
        初始化伤病分析引擎
        
        Args:
            adms_engine: NYK-ADMS 优化引擎实例 (可选)
                - 如果提供，将用于重新求解优化问题
                - 如果不提供，仅执行状态调整计算
            config: 引擎配置 (InjuryAnalysisConfig)
        """
```

### Main Analysis Method

```python
def analyze(
    self,
    input_data: InjuryAnalysisInput,
) -> InjuryAnalysisOutput:
    """
    执行伤病分析
    
    Args:
        input_data: InjuryAnalysisInput 对象
            - player_id: str - 受伤球员 ID
            - player_name: str - 球员名称
            - severity: InjurySeverity - 伤病严重程度
            - onset_month: int - 起始月份 (0=当前)
            - original_pps: float - 原始 PPS
            - original_pot: float - 原始潜力
            - contribution_weight: float - 贡献权重
            
    Returns:
        InjuryAnalysisOutput 对象:
            - scenario: InjuryScenario
            - adjustment_result: InjuryAdjustmentResult
            - executive_summary: ExecutiveSummary
            - technical_detail: TechnicalDetail
            - computation_time_sec: float
    """
```

### Batch Analysis Method

```python
def analyze_all_scenarios(
    self,
    player_id: str,
    player_name: str = "",
    initial_state: Optional[State] = None,
    original_pps: float = 0.0,
    original_pot: float = 0.0,
    contribution_weight: float = 0.0,
) -> Dict[InjurySeverity, InjuryAnalysisOutput]:
    """
    分析所有三种伤病场景
    
    Returns:
        Dict[InjurySeverity, InjuryAnalysisOutput]:
            - InjurySeverity.LIGHT: 轻伤分析结果
            - InjurySeverity.MODERATE: 中伤分析结果 (Phase 2+)
            - InjurySeverity.SEVERE: 重伤分析结果 (Phase 2+)
    """
```

## Configuration

```python
@dataclass
class InjuryAnalysisConfig:
    default_horizon_months: int = 12  # 默认规划时域
    verbose: bool = True              # 输出详细日志
    use_dual_baseline: bool = True    # 使用双基线比较
    cache_baselines: bool = True      # 缓存基线结果
```

## Usage Example

```python
from src.modules.injury_analysis import (
    InjuryAnalysisEngine,
    InjuryAnalysisInput,
)
from src.scenarios.injury import InjurySeverity

# 1. 创建引擎
engine = InjuryAnalysisEngine()

# 2. 准备输入
input_data = InjuryAnalysisInput(
    player_id="jalen_brunson",
    player_name="Jalen Brunson",
    severity=InjurySeverity.LIGHT,
    onset_month=0,
    original_pps=100.0,
    original_pot=80.0,
    contribution_weight=0.3,
)

# 3. 执行分析
output = engine.analyze(input_data)

# 4. 获取结果
print(output.executive_summary.to_text())
print(output.technical_detail.to_json())
```

## Integration with Task 1 Engine

当提供 `adms_engine` 参数时，InjuryAnalysisEngine 将:

1. 调用 `adms_engine.run_horizon()` 获取无伤病基线
2. 应用伤病状态调整
3. 调用 `adms_engine.run_horizon()` 重新求解伤病场景
4. 对比两个优化结果生成报告

**注意**: 伤病分析**不**修改 Task 1 优化模型结构，仅通过状态注入影响输入。

## Error Handling

- 中度/重度伤病场景在 Phase 1 MVP 中返回延迟实现标记
- 引擎不可用时回退到纯计算模式（不执行优化重求解）
- 所有异常捕获并记录，不中断分析流程

## Performance

- 目标: 完整轻伤分析 < 5 分钟 (含优化重求解)
- 纯状态调整计算 < 1 秒
- 基线缓存启用后重复分析性能提升 50%+
