"""
核心类型定义: 枚举和决策变量数据类

论文章节: Section 5 (Decision Variables)
"""

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import List, Optional
import numpy as np


# ============================================================================
# 枚举类型
# ============================================================================

class Position(Enum):
    """球员位置枚举"""
    PG = auto()  # Point Guard (控球后卫)
    SG = auto()  # Shooting Guard (得分后卫)
    SF = auto()  # Small Forward (小前锋)
    PF = auto()  # Power Forward (大前锋)
    C = auto()   # Center (中锋)


class ContractType(Enum):
    """合同类型枚举"""
    STANDARD = auto()   # 标准合同
    MAX = auto()        # 顶薪合同
    MINIMUM = auto()    # 底薪合同
    ROOKIE = auto()     # 新秀合同
    TWO_WAY = auto()    # 双向合同
    EXTENSION = auto()  # 续约合同


class SolverStatus(Enum):
    """求解器状态枚举"""
    OPTIMAL = auto()      # 最优解
    FEASIBLE = auto()     # 可行解（非最优）
    INFEASIBLE = auto()   # 无可行解
    UNBOUNDED = auto()    # 无界
    TIME_LIMIT = auto()   # 超时
    ERROR = auto()        # 求解器错误


# ============================================================================
# 决策变量数据类 (Section 5)
# ============================================================================

@dataclass
class TicketingDecision:
    """
    票务决策 x_tick (Section 5.1)
    
    Attributes:
        p_reg: 常规票价乘数 [0.5, 2.0]
        d_sea: 季票折扣率 [0, 0.5]
        m_prem: 溢价场次乘数 [1.0, 3.0]
    """
    p_reg: float = 1.0
    d_sea: float = 0.1
    m_prem: float = 1.0
    
    def __post_init__(self):
        """验证参数范围"""
        assert 0.5 <= self.p_reg <= 2.0, f"p_reg must be in [0.5, 2.0], got {self.p_reg}"
        assert 0.0 <= self.d_sea <= 0.5, f"d_sea must be in [0, 0.5], got {self.d_sea}"
        assert 1.0 <= self.m_prem <= 3.0, f"m_prem must be in [1.0, 3.0], got {self.m_prem}"
    
    @property
    def effective_price_index(self) -> float:
        """有效票价指数"""
        return self.p_reg * (1 - self.d_sea) * self.m_prem


@dataclass
class MerchDecision:
    """
    商品与赞助决策 x_merc (Section 5.2)
    
    Attributes:
        p_merc: 商品价格乘数 [0.5, 2.0]
        n_spon: 赞助商数量 [0, 20]
        r_stream: 流媒体费率乘数 [0.5, 2.0]
    """
    p_merc: float = 1.0
    n_spon: int = 5
    r_stream: float = 1.0
    
    def __post_init__(self):
        """验证参数范围"""
        assert 0.5 <= self.p_merc <= 2.0, f"p_merc must be in [0.5, 2.0], got {self.p_merc}"
        assert 0 <= self.n_spon <= 20, f"n_spon must be in [0, 20], got {self.n_spon}"
        assert 0.5 <= self.r_stream <= 2.0, f"r_stream must be in [0.5, 2.0], got {self.r_stream}"


@dataclass
class VenueDecision:
    """
    场馆运营决策 x_ven (Section 5.3)
    
    Attributes:
        n_ads: 场馆广告位数量 [0, 100]
        b_maint: 维护预算乘数 [0.5, 2.0]
        p_food: 餐饮价格乘数 [0.5, 2.0]
    """
    n_ads: int = 20
    b_maint: float = 1.0
    p_food: float = 1.0
    
    def __post_init__(self):
        """验证参数范围"""
        assert 0 <= self.n_ads <= 100, f"n_ads must be in [0, 100], got {self.n_ads}"
        assert 0.5 <= self.b_maint <= 2.0, f"b_maint must be in [0.5, 2.0], got {self.b_maint}"
        assert 0.5 <= self.p_food <= 2.0, f"p_food must be in [0.5, 2.0], got {self.p_food}"


@dataclass
class AcquisitionDecision:
    """
    引援决策 x_acq (Section 5.4)
    
    Attributes:
        y_star: 是否引进明星球员 (0/1)
        r_rookie: 新秀引援比例 [0, 1]
        target_positions: 目标位置列表
    """
    y_star: bool = False
    r_rookie: float = 0.2
    target_positions: List[Position] = field(default_factory=list)
    
    def __post_init__(self):
        """验证参数范围"""
        assert 0.0 <= self.r_rookie <= 1.0, f"r_rookie must be in [0, 1], got {self.r_rookie}"


@dataclass
class TradeDecision:
    """
    交易决策 x_trade (Section 5.5)
    
    Attributes:
        n_st: 短期交易数量 [0, 5]
        n_pick_keep: 保留选秀权数量 [0, 7]
        n_pick_up: 获取选秀权数量 [0, 3]
    """
    n_st: int = 0
    n_pick_keep: int = 2
    n_pick_up: int = 0
    
    def __post_init__(self):
        """验证参数范围"""
        assert 0 <= self.n_st <= 5, f"n_st must be in [0, 5], got {self.n_st}"
        assert 0 <= self.n_pick_keep <= 7, f"n_pick_keep must be in [0, 7], got {self.n_pick_keep}"
        assert 0 <= self.n_pick_up <= 3, f"n_pick_up must be in [0, 3], got {self.n_pick_up}"


@dataclass
class ContractDecision:
    """
    合同决策 x_cont (Section 5.6)
    
    Attributes:
        y_ext: 续约年数 [0, 5]
        n_min: 底薪合同数量 [0, 10]
        r_bonus: 奖金比例 [0, 0.3]
        n_waive: 裁员/放弃合同数量 [0, 5]
        extension_targets: 续约目标球员 ID 列表 (FR-C05)
    """
    y_ext: int = 0
    n_min: int = 2
    r_bonus: float = 0.1
    n_waive: int = 0
    extension_targets: Optional[List[str]] = None  # 续约目标球员 ID 列表
    
    def __post_init__(self):
        """验证参数范围"""
        assert 0 <= self.y_ext <= 5, f"y_ext must be in [0, 5], got {self.y_ext}"
        assert 0 <= self.n_min <= 10, f"n_min must be in [0, 10], got {self.n_min}"
        assert 0.0 <= self.r_bonus <= 0.3, f"r_bonus must be in [0, 0.3], got {self.r_bonus}"
        assert 0 <= self.n_waive <= 5, f"n_waive must be in [0, 5], got {self.n_waive}"
        # 初始化空列表以避免 mutable default
        if self.extension_targets is None:
            self.extension_targets = []


@dataclass
class Decision:
    """
    完整决策向量 x_t (Section 5)
    
    包含 6 个决策模块的组合向量。
    """
    ticketing: TicketingDecision = field(default_factory=TicketingDecision)
    merch: MerchDecision = field(default_factory=MerchDecision)
    venue: VenueDecision = field(default_factory=VenueDecision)
    acquisition: AcquisitionDecision = field(default_factory=AcquisitionDecision)
    trade: TradeDecision = field(default_factory=TradeDecision)
    contract: ContractDecision = field(default_factory=ContractDecision)
    
    def to_vector(self) -> np.ndarray:
        """
        序列化为优化器向量格式
        
        Returns:
            np.ndarray: 长度为 18 的决策向量
        """
        return np.array([
            # Ticketing (3)
            self.ticketing.p_reg,
            self.ticketing.d_sea,
            self.ticketing.m_prem,
            # Merch (3)
            self.merch.p_merc,
            float(self.merch.n_spon),
            self.merch.r_stream,
            # Venue (3)
            float(self.venue.n_ads),
            self.venue.b_maint,
            self.venue.p_food,
            # Acquisition (2)
            float(self.acquisition.y_star),
            self.acquisition.r_rookie,
            # Trade (3)
            float(self.trade.n_st),
            float(self.trade.n_pick_keep),
            float(self.trade.n_pick_up),
            # Contract (4)
            float(self.contract.y_ext),
            float(self.contract.n_min),
            float(self.contract.n_waive),
            self.contract.r_bonus,
        ], dtype=np.float64)
    
    @classmethod
    def from_vector(cls, vec: np.ndarray) -> 'Decision':
        """
        从优化器向量反序列化
        
        Args:
            vec: 长度为 18 的决策向量
            
        Returns:
            Decision: 决策对象
        """
        assert len(vec) == 18, f"Expected vector of length 18, got {len(vec)}"
        
        # 辅助函数：裁剪到范围（处理浮点精度问题）
        def clip(val: float, lo: float, hi: float) -> float:
            return max(lo, min(hi, val))
        
        return cls(
            ticketing=TicketingDecision(
                p_reg=clip(float(vec[0]), 0.5, 2.0),
                d_sea=clip(float(vec[1]), 0.0, 0.5),
                m_prem=clip(float(vec[2]), 1.0, 3.0),
            ),
            merch=MerchDecision(
                p_merc=clip(float(vec[3]), 0.5, 2.0),
                n_spon=max(0, min(20, int(round(vec[4])))),
                r_stream=clip(float(vec[5]), 0.5, 2.0),
            ),
            venue=VenueDecision(
                n_ads=max(0, min(100, int(round(vec[6])))),
                b_maint=clip(float(vec[7]), 0.5, 2.0),
                p_food=clip(float(vec[8]), 0.5, 2.0),
            ),
            acquisition=AcquisitionDecision(
                y_star=bool(round(vec[9])),
                r_rookie=clip(float(vec[10]), 0.0, 1.0),
            ),
            trade=TradeDecision(
                n_st=max(0, min(5, int(round(vec[11])))),
                n_pick_keep=max(0, min(7, int(round(vec[12])))),
                n_pick_up=max(0, min(3, int(round(vec[13])))),
            ),
            contract=ContractDecision(
                y_ext=max(0, min(5, int(round(vec[14])))),
                n_min=max(0, min(10, int(round(vec[15])))),
                n_waive=max(0, min(5, int(round(vec[16])))),
                r_bonus=clip(float(vec[17]), 0.0, 0.3),
            ),
        )
    
    @staticmethod
    def vector_dim() -> int:
        """返回决策向量维度"""
        return 18
