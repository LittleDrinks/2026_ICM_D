"""
核心模块: 数据类型、状态和基础结构

包含:
- types.py: 枚举类型和决策变量数据类
- state.py: 状态向量数据类
- params.py: 输入参数数据类
"""

from .types import (
    Position,
    ContractType,
    SolverStatus,
    TicketingDecision,
    MerchDecision,
    VenueDecision,
    AcquisitionDecision,
    TradeDecision,
    ContractDecision,
    Decision,
)
from .state import (
    PlayerState,
    ChemistryState,
    FinancialState,
    MarketState,
    UncertaintyEstimates,
    State,
)
from .params import (
    FixedParameters,
    ConfigurableParameters,
    InitialStateParameters,
    InputParameters,
)

__all__ = [
    # 枚举
    "Position",
    "ContractType",
    "SolverStatus",
    # 决策变量
    "TicketingDecision",
    "MerchDecision",
    "VenueDecision",
    "AcquisitionDecision",
    "TradeDecision",
    "ContractDecision",
    "Decision",
    # 状态
    "PlayerState",
    "ChemistryState",
    "FinancialState",
    "MarketState",
    "UncertaintyEstimates",
    "State",
    # 参数
    "FixedParameters",
    "ConfigurableParameters",
    "InitialStateParameters",
    "InputParameters",
]
