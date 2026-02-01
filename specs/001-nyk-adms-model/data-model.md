# Data Model: NYK-ADMS 核心数据结构

**Feature Branch**: `001-nyk-adms-model`  
**Date**: 2026-02-01

---

## 概述

本文档定义 NYK-ADMS 决策引擎的核心数据模型，包括状态向量、决策变量、场景参数和输入参数。所有设计直接对应论文 T1_8.tex 中的数学符号。

---

## 1. 状态向量 $S_t$ (Eq. 4-12)

### 1.1 球员状态

```python
@dataclass
class PlayerState:
    """单个球员的状态属性"""
    player_id: str           # 唯一标识符
    name: str                # 球员姓名
    position: Position       # 位置 (PG/SG/SF/PF/C)
    age: int                 # 年龄
    experience: int          # NBA 经验年数
    
    # 核心属性 (Eq. 13-15)
    pps: float               # Player Performance Score [0, 100]
    potential: float         # 潜力系数 Pot [0.5, 1.5]
    durability: float        # 耐久性 Dur [0, 100]
    
    # 合同属性
    salary: float            # 当前赛季薪资 Sal ($M)
    remaining_years: int     # 剩余合同年限 Rem [0, 5]
    contract_type: ContractType  # 合同类型枚举
    
    # 状态标记
    is_injured: bool         # 是否受伤
    injury_severity: float   # 伤病严重程度 [0, 1]
```

### 1.2 团队化学反应状态

```python
@dataclass
class ChemistryState:
    """团队化学反应状态变量"""
    streak: int              # 当前连胜(+)/连败(-) Streak_t
    days_stable: int         # 阵容稳定天数 DaysStable_t
    win_rate_recent: float   # 近期胜率 (用于动量计算) [0, 1]
    roster_changes: int      # 本赛季交易次数
```

### 1.3 财务状态

```python
@dataclass
class FinancialState:
    """财务/资产负债状态"""
    cash: float              # 现金 Cash_t ($M)
    debt: float              # 债务 Debt_t ($M)
    cumulative_profit: float # 累积利润 ($M)
    
    # 联盟参数 (时变)
    salary_cap: float        # 当前工资帽 Cap_t ($M)
    luxury_tax_threshold: float  # 奢侈税阈值 ($M)
    apron: float             # 硬上限 apron ($M)
```

### 1.4 市场状态

```python
@dataclass
class MarketState:
    """市场/宏观经济状态"""
    tv_revenue: float        # 电视转播收入 TV_t ($M)
    fan_satisfaction: float  # 球迷满意度 [0, 1]
    market_saturation: float # 市场饱和度 s_sat [0, 1]
    brand_value: float       # 品牌价值 ($M)
```

### 1.5 不确定性参数估计

```python
@dataclass
class UncertaintyEstimates:
    """DRO 模糊集参数估计"""
    mu_hat: np.ndarray       # 均值估计 hat{mu}_t [dim: n_random_vars]
    sigma_hat: np.ndarray    # 标准差估计 hat{sigma}_t
    rho_mu: np.ndarray       # 均值置信半径 rho_{mu,t}
    rho_sigma: np.ndarray    # 标准差置信半径 rho_{sigma,t}
```

### 1.6 完整状态向量

```python
@dataclass
class State:
    """完整状态向量 S_t"""
    t: int                           # 当前月份 [0, H)
    
    # 阵容
    roster: Dict[str, PlayerState]   # 当前阵容 (max 15 players)
    
    # 子状态
    chemistry: ChemistryState
    finance: FinancialState
    market: MarketState
    uncertainty: UncertaintyEstimates
    
    # 计算属性
    @property
    def total_salary(self) -> float:
        """阵容总薪资"""
        return sum(p.salary for p in self.roster.values())
    
    @property
    def team_strength_raw(self) -> float:
        """原始团队强度 TS_raw (Eq. 15)"""
        # 实现见 models/performance.py
        pass
    
    @property
    def is_over_cap(self) -> bool:
        """是否超过工资帽"""
        return self.total_salary > self.finance.salary_cap
```

---

## 2. 决策变量 $\bm{x}_t$ (Section 5)

### 2.1 票务决策

```python
@dataclass
class TicketingDecision:
    """票务决策 x_tick"""
    p_reg: float             # 常规票价乘数 [0.5, 2.0]
    d_sea: float             # 季票折扣率 [0, 0.5]
    m_prem: float            # 溢价场次乘数 [1.0, 3.0]
    
    # 派生
    @property
    def effective_price_index(self) -> float:
        return self.p_reg * (1 - self.d_sea) * self.m_prem
```

### 2.2 商品/赞助决策

```python
@dataclass
class MerchDecision:
    """商品与赞助决策 x_merc"""
    p_merc: float            # 商品价格乘数 [0.5, 2.0]
    n_spon: int              # 赞助商数量 [0, 20]
    r_stream: float          # 流媒体费率乘数 [0.5, 2.0]
```

### 2.3 场馆决策

```python
@dataclass
class VenueDecision:
    """场馆运营决策 x_ven"""
    n_ads: int               # 场馆广告位数量 [0, 100]
    b_maint: float           # 维护预算乘数 [0.5, 2.0]
    p_food: float            # 餐饮价格乘数 [0.5, 2.0]
```

### 2.4 引援决策

```python
@dataclass
class AcquisitionDecision:
    """引援决策 x_acq"""
    y_star: bool             # 是否引进明星球员 (0/1)
    r_rookie: float          # 新秀引援比例 [0, 1]
    target_positions: List[Position]  # 目标位置列表
```

### 2.5 交易决策

```python
@dataclass
class TradeDecision:
    """交易决策 x_trade"""
    n_st: int                # 短期交易数量 [0, 5]
    n_pick_keep: int         # 保留选秀权数量 [0, 7]
    n_pick_up: int           # 获取选秀权数量 [0, 3]
    
    # 具体交易 (可选，详细规划)
    trades: List[TradeProposal]  
```

### 2.6 合同决策

```python
@dataclass
class ContractDecision:
    """合同决策 x_cont"""
    y_ext: int               # 续约年数 [0, 5]
    n_min: int               # 底薪合同数量 [0, 10]
    r_bonus: float           # 奖金比例 [0, 0.3]
    
    # 具体续约 (可选)
    extensions: List[ContractExtension]
```

### 2.7 完整决策向量

```python
@dataclass
class Decision:
    """完整决策向量 x_t"""
    ticketing: TicketingDecision
    merch: MerchDecision
    venue: VenueDecision
    acquisition: AcquisitionDecision
    trade: TradeDecision
    contract: ContractDecision
    
    def to_vector(self) -> np.ndarray:
        """序列化为优化器向量格式"""
        pass
    
    @classmethod
    def from_vector(cls, vec: np.ndarray) -> 'Decision':
        """从优化器向量反序列化"""
        pass
```

---

## 3. 场景参数 $\xi$ (Section 4-5)

### 3.1 随机参数结构

```python
@dataclass
class ScenarioParameters:
    """单个场景的随机参数 xi_omega"""
    omega_id: int            # 场景编号
    probability: float       # 场景概率 [0, 1]
    
    # 伤病场景
    injury_rates: Dict[str, float]  # {player_id: injury_probability}
    injury_severity: Dict[str, float]  # {player_id: severity if injured}
    
    # 宏观经济场景
    macro_shock: float       # 宏观收入冲击 [-0.3, 0.3]
    
    # 新秀发展场景
    rookie_growth: float     # 新秀成长因子 [0.5, 1.5]
    
    # 市场需求场景
    demand_shock: float      # 需求冲击 [0.7, 1.3]
```

### 3.2 场景集

```python
@dataclass
class ScenarioSet:
    """场景集 Omega"""
    scenarios: List[ScenarioParameters]
    
    @property
    def size(self) -> int:
        return len(self.scenarios)
    
    def expected_value(self, values: np.ndarray) -> float:
        """计算期望值"""
        probs = np.array([s.probability for s in self.scenarios])
        return np.dot(probs, values)
    
    def cvar(self, values: np.ndarray, alpha: float = 0.95) -> float:
        """计算 CVaR_alpha"""
        # 实现 Eq. 32-33
        pass
```

---

## 4. 输入参数 (Table 1)

### 4.1 固定参数

```python
@dataclass
class FixedParameters:
    """论文 Table 1 中的固定参数"""
    # 时间范围
    H: int = 120             # 规划期限 (月)
    delta_t: int = 1         # 时间步长 (月)
    T0: int = 24             # 竞争力窗口 (月)
    
    # 风险参数
    alpha: float = 0.95      # CVaR 置信水平
    eta: float = 0.25        # 风险预算
    
    # 竞争力约束
    S_min: float = 0.48      # 最低竞争力阈值
    
    # 财务约束
    r_debt: float = 0.05     # 债务利率 (年化)
    min_dscr: float = 1.2    # 最低偿债覆盖率
    
    # 阵容约束
    roster_min: int = 14     # 最少阵容人数
    roster_max: int = 15     # 最多阵容人数
```

### 4.2 可配置参数

```python
@dataclass
class ConfigurableParameters:
    """可配置/估计的参数"""
    # 绩效模型参数
    a0: float = 0.0          # 胜场映射截距 (Eq. 3)
    a1: float = 1.0          # 胜场映射斜率 (Eq. 3)
    
    # 化学反应参数
    chem_base: float = 1.0   # 化学基础系数
    chem_streak: float = 0.05  # 连胜增益
    chem_stability: float = 0.02  # 稳定性增益
    
    # 教练效应参数
    coach_effect: float = 1.0  # 教练系数
    
    # 饱和度参数
    sat_alpha: float = 0.5   # 饱和度计算参数
    sat_beta: float = 0.3
    
    # 场景生成
    n_scenarios: int = 100   # 场景数量
    random_seed: int = 42    # 随机种子
    
    # 优化器参数
    bundle_max_iter: int = 100  # Bundle Method 最大迭代
    bundle_tol: float = 1e-4    # 收敛容差
    bundle_step: float = 0.1    # 步长参数
```

### 4.3 初始状态参数

```python
@dataclass  
class InitialStateParameters:
    """初始状态 S_0 参数"""
    # 财务
    initial_cash: float = 50.0    # 初始现金 ($M)
    initial_debt: float = 100.0   # 初始债务 ($M)
    
    # 联盟
    cap_2026: float = 140.0       # 2025-26 工资帽 ($M)
    cap_growth: float = 0.05      # 工资帽年增长率
    
    # 阵容 (从文件加载或模拟)
    roster_file: Optional[str] = None
    
    # 市场
    initial_fan_sat: float = 0.7  # 初始球迷满意度
    initial_brand: float = 3000.0 # 初始品牌价值 ($M)
```

### 4.4 完整输入配置

```python
@dataclass
class InputParameters:
    """完整输入参数集"""
    fixed: FixedParameters
    configurable: ConfigurableParameters
    initial: InitialStateParameters
    
    @classmethod
    def from_yaml(cls, path: str) -> 'InputParameters':
        """从 YAML 配置文件加载"""
        pass
    
    def validate(self) -> List[str]:
        """验证参数完整性，返回错误列表"""
        errors = []
        if self.fixed.alpha < 0 or self.fixed.alpha > 1:
            errors.append("alpha must be in [0, 1]")
        # ... 其他验证
        return errors
```

---

## 5. 输出结构

### 5.1 求解结果

```python
@dataclass
class SolverResult:
    """单月优化求解结果"""
    t: int                   # 月份
    status: SolverStatus     # 求解状态
    
    # 最优解
    decision: Decision       # 最优决策
    objective_value: float   # 目标函数值
    
    # 诊断信息
    iterations: int          # 迭代次数
    solve_time: float        # 求解时间 (秒)
    gap: float               # 最优性间隙
    
    # 场景分析
    worst_case_profit: float # 最差场景利润
    expected_profit: float   # 期望利润
    cvar_profit: float       # CVaR 利润

    # 风险诊断（论文要求输出）
    cvar_activation_rate: float  # CVaR 约束激活率
    lambda_cvar: float           # CVaR 影子价格
    cvar_budget_slack: float     # CVaR 预算裕度
```

### 5.2 Year-1 Action Plan

```python
@dataclass
class Year1ActionPlan:
    """第一年行动计划 (核心输出)"""
    # 汇总
    planning_horizon: str    # "2026-2027 Season"
    
    # 按月决策
    monthly_decisions: List[Decision]  # 12 个月的决策
    
    # 关键行动摘要
    key_actions: List[str]   # 人类可读的关键行动
    
    # 财务预测
    projected_profit: float  # 预计利润
    projected_wins: int      # 预计胜场
    
    # 风险评估
    confidence_interval: Tuple[float, float]  # 利润 95% 置信区间

    # CVaR 诊断摘要
    cvar_activation_rate: float  # CVaR 约束激活率（年度汇总）
    lambda_cvar: float           # CVaR 影子价格（年度汇总）
    
    def to_markdown(self) -> str:
        """生成 Markdown 格式报告"""
        pass
    
    def to_json(self) -> str:
        """生成 JSON 格式 (机器可读)"""
        pass
```

---

## 6. 枚举与类型

```python
from enum import Enum, auto

class Position(Enum):
    PG = auto()  # Point Guard
    SG = auto()  # Shooting Guard
    SF = auto()  # Small Forward
    PF = auto()  # Power Forward
    C = auto()   # Center

class ContractType(Enum):
    STANDARD = auto()
    MAX = auto()
    MINIMUM = auto()
    ROOKIE = auto()
    TWO_WAY = auto()
    EXTENSION = auto()

class SolverStatus(Enum):
    OPTIMAL = auto()
    FEASIBLE = auto()
    INFEASIBLE = auto()
    UNBOUNDED = auto()
    TIME_LIMIT = auto()
    ERROR = auto()
```

---

## 7. 关系图

```text
┌─────────────────────────────────────────────────────────────┐
│                         State (S_t)                         │
├──────────────┬──────────────┬───────────────┬───────────────┤
│ roster       │ chemistry    │ finance       │ market        │
│ Dict[Player] │ ChemistryS   │ FinancialS    │ MarketS       │
└──────┬───────┴──────────────┴───────┬───────┴───────────────┘
       │                              │
    │  Eq. 5-12                    │
       ▼                              ▼
┌──────────────┐              ┌───────────────┐
│ Decision     │─────────────>│ Next State    │
│ (x_t)        │              │ (S_{t+1})     │
└──────────────┘              └───────────────┘
       │
       │  6 modules
       ▼
┌──────────────────────────────────────────────────────────────┐
│  ticketing │ merch │ venue │ acquisition │ trade │ contract │
└──────────────────────────────────────────────────────────────┘
```

---

## 8. 文件-模型映射

| 数据结构 | 源文件 | 论文章节 |
|----------|--------|----------|
| `State`, `PlayerState` | `src/core/state.py` | Section 3 |
| `Decision`, `*Decision` | `src/core/types.py` | Section 5 |
| `ScenarioParameters` | `src/scenarios/generator.py` | Section 4 |
| `InputParameters` | `src/engine/inputs.py` | Table 1 |
| `SolverResult` | `src/solver/objective.py` | Section 6 |
| `Year1ActionPlan` | `src/engine/output.py` | Section 7 |
