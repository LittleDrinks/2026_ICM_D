"""
状态向量定义: S_t 及其组件

论文章节: Section 3 (State Space), Eq. 8-15
"""

from dataclasses import dataclass, field
from typing import Dict, Optional, List
import numpy as np

from .types import Position, ContractType


@dataclass
class PlayerState:
    """
    单个球员的状态属性 (Eq. 2-4, 12-15)
    
    Attributes:
        player_id: 唯一标识符
        name: 球员姓名
        position: 位置 (PG/SG/SF/PF/C)
        age: 年龄
        experience: NBA 经验年数
        pps: Player Performance Score [0, 100] (Eq. 2)
        potential: 潜力系数 Pot [0.5, 1.5] (Eq. 3)
        durability: 耐久性 Dur [0, 100] (Eq. 14)
        salary: 当前赛季薪资 Sal ($M)
        remaining_years: 剩余合同年限 Rem [0, 5] (Eq. 15)
        contract_type: 合同类型枚举
        is_injured: 是否受伤
        injury_severity: 伤病严重程度 [0, 1]
        
        # Table 1 属性 (Eq. 13 - PPS 权重分解)
        offense: 进攻评分 O_{i,t} [0, 100]
        impact: 影响力评分 I_{i,t} [0, 100]
        playmaking: 组织评分 P_{i,t} [0, 100]
        defense: 防守评分 D_{i,t} [0, 100]
        rebounding: 篮板评分 R_{i,t} [0, 100]
        athleticism: 运动能力 A_{i,t} [0, 100]
        brand: 品牌价值 B_{i,t} [0, 100]
        expected_minutes: 预期上场时间 E[Min_{i,t}] [0, 48]
    """
    player_id: str
    name: str
    position: Position
    age: int
    experience: int
    
    # 核心属性 (Eq. 2-4)
    pps: float = 50.0
    potential: float = 1.0
    durability: float = 80.0
    
    # 合同属性
    salary: float = 5.0
    remaining_years: int = 2
    contract_type: ContractType = ContractType.STANDARD
    
    # 状态标记
    is_injured: bool = False
    injury_severity: float = 0.0
    
    # Table 1 属性 (FR-B01, FR-B03) - 7 个属性 + expected_minutes
    # 若为 None，compute_pps() 将使用回退逻辑从 pps 字段推导
    offense: Optional[float] = None
    impact: Optional[float] = None
    playmaking: Optional[float] = None
    defense: Optional[float] = None
    rebounding: Optional[float] = None
    athleticism: Optional[float] = None
    brand: Optional[float] = None
    expected_minutes: Optional[float] = None  # 若为 None，使用薪资启发式
    
    def __post_init__(self):
        """验证参数范围"""
        assert 0.0 <= self.pps <= 100.0, f"pps must be in [0, 100], got {self.pps}"
        assert 0.5 <= self.potential <= 1.5, f"potential must be in [0.5, 1.5], got {self.potential}"
        assert 0.0 <= self.durability <= 100.0, f"durability must be in [0, 100], got {self.durability}"
        assert 0 <= self.remaining_years <= 5, f"remaining_years must be in [0, 5], got {self.remaining_years}"
        assert 0.0 <= self.injury_severity <= 1.0, f"injury_severity must be in [0, 1], got {self.injury_severity}"
        # 验证 Table 1 属性范围 (若存在)
        for attr_name in ['offense', 'impact', 'playmaking', 'defense', 'rebounding', 'athleticism', 'brand']:
            val = getattr(self, attr_name, None)
            if val is not None:
                assert 0.0 <= val <= 100.0, f"{attr_name} must be in [0, 100], got {val}"
        if self.expected_minutes is not None:
            assert 0.0 <= self.expected_minutes <= 48.0, f"expected_minutes must be in [0, 48], got {self.expected_minutes}"


@dataclass
class ChemistryState:
    """
    团队化学反应状态变量 (Eq. 5, 10-11)
    
    Attributes:
        streak: 当前连胜(+)/连败(-) Streak_t (Eq. 11)
        days_stable: 阵容稳定天数 DaysStable_t (Eq. 10)
        win_rate_recent: 近期胜率 [0, 1]
        roster_changes: 本赛季交易次数
        season_wins: 本赛季累计胜场数
        season_losses: 本赛季累计负场数
    """
    streak: int = 0
    days_stable: int = 0
    win_rate_recent: float = 0.5
    roster_changes: int = 0
    season_wins: int = 0
    season_losses: int = 0
    
    def __post_init__(self):
        """验证参数范围"""
        assert 0.0 <= self.win_rate_recent <= 1.0, f"win_rate_recent must be in [0, 1], got {self.win_rate_recent}"
        assert self.roster_changes >= 0, f"roster_changes must be >= 0, got {self.roster_changes}"
        assert self.season_wins >= 0, f"season_wins must be >= 0, got {self.season_wins}"
        assert self.season_losses >= 0, f"season_losses must be >= 0, got {self.season_losses}"


@dataclass
class DeadMoneyItem:
    """
    裁员/放弃合同产生的死钱
    
    Attributes:
        annual_hit: 年度工资帽占用 ($M/年)
        months_remaining: 剩余月数
    """
    annual_hit: float
    months_remaining: int


@dataclass
class FinancialState:
    """
    财务/资产负债状态 (Eq. 8-9)
    
    Attributes:
        cash: 现金 Cash_t ($M) (Eq. 8)
        debt: 债务 Debt_t ($M) (Eq. 9)
        cumulative_profit: 累积利润 ($M)
        salary_cap: 当前工资帽 Cap_t ($M)
        luxury_tax_threshold: 奢侈税阈值 ($M)
        apron: 硬上限 apron ($M)
        dead_money: 裁员死钱列表
    """
    cash: float = 50.0
    debt: float = 100.0
    cumulative_profit: float = 0.0
    dead_money: List[DeadMoneyItem] = field(default_factory=list)
    
    # 联盟参数 (时变)
    salary_cap: float = 140.0
    luxury_tax_threshold: float = 170.0
    apron: float = 189.0
    
    def __post_init__(self):
        """验证参数范围"""
        assert self.cash >= 0, f"cash must be >= 0, got {self.cash}"
        assert self.debt >= 0, f"debt must be >= 0, got {self.debt}"
        if self.dead_money is None:
            self.dead_money = []


@dataclass
class MarketState:
    """
    市场/宏观经济状态
    
    Attributes:
        tv_revenue: 全美电视转播收入 ($M) (renamed from generic tv_revenue)
        rsn_revenue: 地方体育电视网收入 ($M)
        streaming_revenue: 流媒体版权收入 ($M)
        fan_satisfaction: 球迷满意度 [0, 1]
        market_saturation: 市场饱和度 s_sat [0, 1]
        brand_value: 品牌价值 ($M)
        
        # 宏观经济数据 (Eq.20 M_macro)
        disp_income: 纽约地区可支配收入 ($/年)
        baseline_di: 基准可支配收入 ($/年)
        unemployment: 失业率 [0, 1]
        alt_sports_attn: 替代体育关注度 [0, 1]
    """
    tv_revenue: float = 100.0        # National TV
    rsn_revenue: float = 50.0        # Local RSN (New in Task 3, default provided)
    streaming_revenue: float = 10.0  # Streaming (New in Task 3)
    fan_satisfaction: float = 0.7
    market_saturation: float = 0.6
    brand_value: float = 3000.0
    
    # 宏观经济数据 (Eq.20 M_macro) - 来自 macro.csv
    disp_income: float = 72000.0       # 纽约地区可支配收入 ($/年)
    baseline_di: float = 70000.0       # 基准可支配收入 ($/年)
    unemployment: float = 0.04         # 失业率 [0, 1]
    alt_sports_attn: float = 0.10      # 替代体育关注度 [0, 1]
    
    def __post_init__(self):
        """验证参数范围"""
        assert 0.0 <= self.fan_satisfaction <= 1.0, f"fan_satisfaction must be in [0, 1], got {self.fan_satisfaction}"
        assert 0.0 <= self.market_saturation <= 1.0, f"market_saturation must be in [0, 1], got {self.market_saturation}"
        assert 0.0 <= self.unemployment <= 1.0, f"unemployment must be in [0, 1], got {self.unemployment}"
        assert 0.0 <= self.alt_sports_attn <= 1.0, f"alt_sports_attn must be in [0, 1], got {self.alt_sports_attn}"


@dataclass
class UncertaintyEstimates:
    """
    DRO 模糊集参数估计 (Eq. 16)
    
    Attributes:
        mu_hat: 均值估计 hat{mu}_t [dim: n_random_vars]
        sigma_hat: 标准差估计 hat{sigma}_t
        rho_mu: 均值置信半径 rho_{mu,t}
        rho_sigma: 标准差置信半径 rho_{sigma,t}
    """
    mu_hat: np.ndarray = field(default_factory=lambda: np.zeros(10))
    sigma_hat: np.ndarray = field(default_factory=lambda: np.ones(10))
    rho_mu: np.ndarray = field(default_factory=lambda: np.ones(10) * 0.1)
    rho_sigma: np.ndarray = field(default_factory=lambda: np.ones(10) * 0.1)
    
    def __post_init__(self):
        """确保数组类型"""
        self.mu_hat = np.asarray(self.mu_hat, dtype=np.float64)
        self.sigma_hat = np.asarray(self.sigma_hat, dtype=np.float64)
        self.rho_mu = np.asarray(self.rho_mu, dtype=np.float64)
        self.rho_sigma = np.asarray(self.rho_sigma, dtype=np.float64)
        
        # 验证维度一致
        n = len(self.mu_hat)
        assert len(self.sigma_hat) == n, "sigma_hat must have same length as mu_hat"
        assert len(self.rho_mu) == n, "rho_mu must have same length as mu_hat"
        assert len(self.rho_sigma) == n, "rho_sigma must have same length as mu_hat"


@dataclass
class State:
    """
    完整状态向量 S_t (Section 3, Eq. 8)
    
    Attributes:
        t: 当前月份 [0, H)
        roster: 当前阵容 (max 15 players)
        chemistry: 化学反应状态
        finance: 财务状态
        market: 市场状态
        uncertainty: 不确定性参数估计
    """
    t: int = 0
    roster: Dict[str, PlayerState] = field(default_factory=dict)
    chemistry: ChemistryState = field(default_factory=ChemistryState)
    finance: FinancialState = field(default_factory=FinancialState)
    market: MarketState = field(default_factory=MarketState)
    uncertainty: UncertaintyEstimates = field(default_factory=UncertaintyEstimates)
    
    def __post_init__(self):
        """验证阵容约束"""
        # 阵容大小约束在软约束中处理（允许临时违反）
        pass
    
    @property
    def total_salary(self) -> float:
        """阵容总薪资 ($M)"""
        roster_salary = sum(p.salary for p in self.roster.values())
        dead_money_annual = sum(item.annual_hit for item in self.finance.dead_money)
        return roster_salary + dead_money_annual
    
    @property
    def roster_size(self) -> int:
        """阵容人数"""
        return len(self.roster)
    
    @property
    def is_over_cap(self) -> bool:
        """是否超过工资帽"""
        return self.total_salary > self.finance.salary_cap
    
    @property
    def is_over_luxury_tax(self) -> bool:
        """是否超过奢侈税阈值"""
        return self.total_salary > self.finance.luxury_tax_threshold
    
    @property
    def is_over_apron(self) -> bool:
        """是否超过硬上限"""
        return self.total_salary > self.finance.apron
    
    @property
    def cap_space(self) -> float:
        """工资帽剩余空间 ($M)（可为负）"""
        return self.finance.salary_cap - self.total_salary
    
    def get_players_by_position(self, position: Position) -> list:
        """按位置获取球员列表"""
        return [p for p in self.roster.values() if p.position == position]
    
    def get_average_pps(self) -> float:
        """获取阵容平均 PPS"""
        if not self.roster:
            return 0.0
        return sum(p.pps for p in self.roster.values()) / len(self.roster)
    
    def get_weighted_pps(self) -> float:
        """获取薪资加权 PPS（越高薪应有越高 PPS）"""
        if not self.roster:
            return 0.0
        total_salary = self.total_salary
        if total_salary == 0:
            return self.get_average_pps()
        return sum(p.pps * p.salary for p in self.roster.values()) / total_salary
    
    def copy(self) -> 'State':
        """
        创建状态的深拷贝（优化版本）
        
        Returns:
            State: 新的状态对象
        """
        import copy
        
        # 优化：手动复制嵌套结构以避免深度递归
        new_roster = {}
        for player_id, player in self.roster.items():
            # 复制 PlayerState（dataclass）
            new_roster[player_id] = PlayerState(
                player_id=player.player_id,
                name=player.name,
                position=player.position,
                age=player.age,
                experience=player.experience,
                pps=player.pps,
                potential=player.potential,
                durability=player.durability,
                salary=player.salary,
                remaining_years=player.remaining_years,
                contract_type=player.contract_type,
                is_injured=player.is_injured,
                injury_severity=player.injury_severity,
                offense=player.offense,
                impact=player.impact,
                playmaking=player.playmaking,
                defense=player.defense,
                rebounding=player.rebounding,
                athleticism=player.athleticism,
                brand=player.brand,
                expected_minutes=player.expected_minutes
            )
        
        # 复制其他状态（使用 dataclass 的 replace 或手动构造）
        new_chemistry = ChemistryState(
            streak=self.chemistry.streak,
            days_stable=self.chemistry.days_stable,
            win_rate_recent=self.chemistry.win_rate_recent,
            roster_changes=self.chemistry.roster_changes,
            season_wins=self.chemistry.season_wins,
            season_losses=self.chemistry.season_losses
        )
        
        new_dead_money = [
            DeadMoneyItem(annual_hit=item.annual_hit, months_remaining=item.months_remaining)
            for item in self.finance.dead_money
        ]
        
        new_finance = FinancialState(
            cash=self.finance.cash,
            debt=self.finance.debt,
            cumulative_profit=self.finance.cumulative_profit,
            dead_money=new_dead_money,
            salary_cap=self.finance.salary_cap,
            luxury_tax_threshold=self.finance.luxury_tax_threshold,
            apron=self.finance.apron
        )
        
        new_market = MarketState(
            tv_revenue=self.market.tv_revenue,
            fan_satisfaction=self.market.fan_satisfaction,
            market_saturation=self.market.market_saturation,
            brand_value=self.market.brand_value
        )
        
        # 复制 numpy 数组
        new_uncertainty = UncertaintyEstimates(
            mu_hat=self.uncertainty.mu_hat.copy(),
            sigma_hat=self.uncertainty.sigma_hat.copy(),
            rho_mu=self.uncertainty.rho_mu.copy(),
            rho_sigma=self.uncertainty.rho_sigma.copy()
        )
        
        return State(
            t=self.t,
            roster=new_roster,
            chemistry=new_chemistry,
            finance=new_finance,
            market=new_market,
            uncertainty=new_uncertainty
        )
