"""
Task 5: 伤病场景定义

论文章节: T5.tex Table (Injury Severity Scenarios)

三种固定场景:
- 轻伤 (Light): delta=0.2, phi_PPS=0.9, phi_Pot=1.0, recovery=1月
- 中伤 (Moderate): delta=0.5, phi_PPS=0.6, phi_Pot=0.8, recovery=3月  
- 重伤 (Severe): delta=0.8, phi_PPS=0.2, phi_Pot=0.3, recovery=6月
"""

from dataclasses import dataclass
from enum import Enum
from typing import Dict, Any


class InjurySeverity(Enum):
    """伤病严重程度等级"""
    LIGHT = "light"      # 轻伤: delta = 0.2
    MODERATE = "moderate"  # 中伤: delta = 0.5
    SEVERE = "severe"     # 重伤: delta = 0.8


# T5.tex Table: 固定参数集
INJURY_PARAMS: Dict[InjurySeverity, Dict[str, Any]] = {
    InjurySeverity.LIGHT: {
        "delta": 0.2,
        "phi_PPS": 0.9,   # PPS 保留率
        "phi_Pot": 1.0,   # 潜力保留率 (轻伤不影响)
        "recovery_months": 1,
        "star_revenue_multiplier": 1.0,  # 轻伤星光收入不变
    },
    InjurySeverity.MODERATE: {
        "delta": 0.5,
        "phi_PPS": 0.6,
        "phi_Pot": 0.8,
        "recovery_months": 3,
        "star_revenue_multiplier": 0.5,  # (1 - delta)
    },
    InjurySeverity.SEVERE: {
        "delta": 0.8,
        "phi_PPS": 0.2,
        "phi_Pot": 0.3,
        "recovery_months": 6,
        "star_revenue_multiplier": 0.2,  # (1 - delta)
    },
}


@dataclass(frozen=True)
class InjuryScenario:
    """
    伤病场景数据类
    
    T5.tex: 固定场景参数，不支持外部参数化
    
    Attributes:
        severity: 伤病严重程度 (InjurySeverity)
        delta: 严重度系数 [0, 1]
        phi_PPS: PPS 调整系数 (Eq. pps_inj)
        phi_Pot: 潜力调整系数 (Eq. pot_inj)
        recovery_months: 恢复时长 (月)
        star_revenue_multiplier: 星光收入乘数 (Eq. star_rule)
    """
    severity: InjurySeverity
    delta: float
    phi_PPS: float
    phi_Pot: float
    recovery_months: int
    star_revenue_multiplier: float
    
    @classmethod
    def from_severity(cls, severity: InjurySeverity) -> "InjuryScenario":
        """
        从严重程度创建场景
        
        Args:
            severity: InjurySeverity 枚举值
            
        Returns:
            InjuryScenario: 对应的伤病场景
        """
        params = INJURY_PARAMS[severity]
        return cls(
            severity=severity,
            delta=params["delta"],
            phi_PPS=params["phi_PPS"],
            phi_Pot=params["phi_Pot"],
            recovery_months=params["recovery_months"],
            star_revenue_multiplier=params["star_revenue_multiplier"],
        )
    
    @classmethod
    def light(cls) -> "InjuryScenario":
        """创建轻伤场景 (delta=0.2)"""
        return cls.from_severity(InjurySeverity.LIGHT)
    
    @classmethod
    def moderate(cls) -> "InjuryScenario":
        """创建中伤场景 (delta=0.5)"""
        return cls.from_severity(InjurySeverity.MODERATE)
    
    @classmethod
    def severe(cls) -> "InjuryScenario":
        """创建重伤场景 (delta=0.8)"""
        return cls.from_severity(InjurySeverity.SEVERE)
    
    def is_in_recovery(self, months_since_onset: int) -> bool:
        """
        检查是否在恢复期内
        
        Args:
            months_since_onset: 自受伤起经过的月数
            
        Returns:
            bool: True 表示仍在恢复期
        """
        return 0 <= months_since_onset < self.recovery_months
    
    def __repr__(self) -> str:
        return (
            f"InjuryScenario({self.severity.value}: "
            f"delta={self.delta}, phi_PPS={self.phi_PPS}, "
            f"recovery={self.recovery_months}mo)"
        )


# 便捷访问
LIGHT_INJURY = InjuryScenario.light()
MODERATE_INJURY = InjuryScenario.moderate()
SEVERE_INJURY = InjuryScenario.severe()

ALL_SCENARIOS = [LIGHT_INJURY, MODERATE_INJURY, SEVERE_INJURY]
