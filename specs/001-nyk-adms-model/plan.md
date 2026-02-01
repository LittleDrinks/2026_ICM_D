# Implementation Plan: NYK-ADMS 决策引擎 1:1 完美实现

**Branch**: `001-nyk-adms-model` | **Date**: 2026-02-01 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `specs/001-nyk-adms-model/spec.md`

---

## Summary

实现 NYK-ADMS（纽约尼克斯自动化动态管理系统），一个基于分布鲁棒滚动窗口随机混合整数规划（RH-SMIP）的 10 年特许经营决策引擎。核心技术方法：CVaR 尾部风险预算 + DRO 分布鲁棒优化 + Proximal Bundle Method 求解，完整复刻论文 T1_8.tex 中的所有数学公式（共 18 个核心方程）。

---

## Technical Context

**Language/Version**: Python 3.11+  
**Primary Dependencies**: NumPy, SciPy, Pandas, CVXPY, HiGHS  
**Storage**: JSON/YAML 配置文件 + CSV 数据文件  
**Testing**: pytest（单元测试 + 集成测试）  
**Target Platform**: 跨平台（Windows/Linux/macOS）  
**Project Type**: Single project（Python 包结构）  
**Performance Goals**: 单次月度优化求解 < 1 小时  
**Constraints**: 场景集默认 100 个，可扩展；内存 < 8GB  
**Scale/Scope**: 120 个月（10 年）滚动优化，14-15 名球员阵容

---

## Constitution Check

*GATE: 必须在 Phase 0 研究前通过。Phase 1 设计后重新检查。*

| 宪法原则 | 状态 | 验证方式 |
|----------|------|----------|
| I. 论文完美复刻（1:1 保真度） | ✅ 通过 | 所有 18 个公式逐一实现，代码注释映射到论文编号 |
| II. 测试驱动再现 | ✅ 通过 | 单元测试覆盖每个公式；集成测试覆盖基线对比 |
| III. 完整输入规范（Table 1 驱动） | ✅ 通过 | 60+ 输入参数全部有加载接口，缺失时阻断求解器 |
| IV. 环境与再现栈 | ✅ 通过 | environment.yml 固定所有依赖 |
| V. 可解释输出语义 | ✅ 通过 | Year-1 Action Plan 机器可读 + 业务可执行 |
| 语言政策（中文优先） | ✅ 通过 | 文档/注释中文，变量/函数名英文 |
| MVP 实现策略 | ✅ 通过 | 未实现模块使用 NotImplementedError + TODO |
| 代码多文件结构 | ✅ 通过 | 按论文章节组织，200-500 行/文件 |

---

## Project Structure

### Documentation (this feature)

```text
specs/001-nyk-adms-model/
├── plan.md              # 本文件（实现计划）
├── research.md          # Phase 0 输出：研究与决策
├── data-model.md        # Phase 1 输出：数据模型设计
├── quickstart.md        # Phase 1 输出：快速启动指南
├── contracts/           # Phase 1 输出：API 契约
│   └── formula-mapping.md  # 公式-代码映射表
└── tasks.md             # Phase 2 输出：任务分解
```

### Source Code (repository root)

```text
src/
├── core/                    # 核心数据结构（状态 S_t）
│   ├── __init__.py
│   ├── state.py             # 状态向量定义 (Eq. 8) [FR-A01~A06]
│   ├── player.py            # 球员属性结构 [FR-A02]
│   └── types.py             # 通用类型、枚举、常量
│
├── models/                  # 性能和财务模型（Section 3-4）
│   ├── __init__.py
│   ├── performance.py       # PPS, TS_raw, 化学系数 (Eq. 2-7) [FR-C01~C09]
│   ├── finance.py           # 收益、成本、利润 (Eq. 宏观, 饱和度, 收入成本) [FR-D01~D11]
│   ├── dynamics.py          # 状态更新方程 (Eq. 8-15) [FR-B01~B08]
│   └── functions.py         # 占位符函数 f_gate, f_merc, f_perf, g [FR-D05, D06, C08, C05]
│
├── scenarios/               # 场景生成与 DRO（Section 4-5）
│   ├── __init__.py
│   ├── generator.py         # 场景生成器 [FR-G01]
│   └── ambiguity.py         # 模糊集定义与 moment 约束 (Eq. 16) [FR-F02]
│
├── solver/                  # 优化求解器（Section 5-6）
│   ├── __init__.py
│   ├── objective.py         # 目标函数构建 (Eq. 主目标) [FR-F01]
│   ├── constraints.py       # 约束条件 (Eq. 流动性, DSCR, CVaR) [FR-F03~F09]
│   ├── lagrangian.py        # Lagrangian 松弛与对偶分解 [FR-G03]
│   ├── bundle.py            # Proximal Bundle 主问题 [FR-G05~G09]
│   ├── subproblems.py       # 6 个决策模块的子问题 [FR-G04]
│   ├── calibration.py       # 权重 w 内生校准 [FR-G02]
│   └── feasibility.py       # 可行性泵恢复 [FR-G10]
│
├── engine/                  # 决策引擎与月度滚动优化
│   ├── __init__.py
│   ├── rolling_horizon.py   # 滚动优化主循环 [User Story 2]
│   ├── inputs.py            # Table 1 输入验证与加载 [FR-I01~I13]
│   └── output.py            # Year-1 Action Plan 输出格式化 [User Story 1]
│
├── baselines/               # 基线对比实验
│   ├── __init__.py
│   ├── greedy_win.py        # B1: w=0 [FR-H01]
│   ├── profit_first.py      # B2: w=1 [FR-H02]
│   ├── deterministic.py     # B3: 无 DRO/CVaR [FR-H03]
│   └── metrics.py           # M1, M2, M3 评估指标 [FR-H04~H06]
│
├── data/                    # 数据与配置
│   ├── __init__.py
│   ├── mock/                # 模拟数据生成器
│   │   ├── players.py       # 球员模拟数据
│   │   ├── macro.py         # 宏观经济模拟数据
│   │   └── scenarios.py     # 场景模拟数据
│   ├── loaders/             # 真实数据加载器接口
│   │   ├── nba_salaries.py  # NBA 工资帽/薪资加载
│   │   └── parameters.py    # 配置参数加载
│   └── config/              # 默认配置文件
│       ├── defaults.yaml    # 默认参数值
│       └── schema.json      # 输入参数 schema
│
└── utils/                   # 通用工具
    ├── __init__.py
    ├── logging.py           # 中文日志
    ├── io.py                # 数据 I/O
    └── validation.py        # 输入验证

tests/
├── unit/                    # 单元测试（公式验证）
│   ├── test_performance.py  # PPS, TS_raw 等公式测试
│   ├── test_finance.py      # 收益、成本公式测试
│   ├── test_dynamics.py     # 状态更新方程测试
│   ├── test_constraints.py  # 约束公式测试
│   └── test_functions.py    # 占位符函数测试
│
├── integration/             # 集成测试
│   ├── test_engine.py       # 决策引擎端到端测试
│   ├── test_baselines.py    # 基线对比测试
│   └── test_rolling.py      # 滚动优化测试
│
└── conftest.py              # pytest 配置与 fixtures

docs/
├── formula-mapping.md       # 论文公式 → 代码位置映射表 [FR-J02]
└── quickstart.md            # 快速启动指南
```

**Structure Decision**: 采用 Constitution 推荐的单项目结构，按论文章节组织模块。每个源文件控制在 200-500 行，内聚性高。

---

## Complexity Tracking

无宪法违反需要记录。

---

## Phase 0: Research & Decisions

### 0.1 技术决策摘要

| 决策点 | 选择 | 理由 |
|--------|------|------|
| 优化求解器 | CVXPY + HiGHS | 开源免费，QP+MIP 能力，无需商业许可证 |
| 场景集规模 | 默认 100，可配置 | 平衡精度与效率 |
| 数据策略 | 混合（真实核心参数 + 模拟其他） | 避免爬虫，快速原型验证 |
| 占位符函数 | 标准形式（线性/logistic） | 可配置参数，"可修改"注释 |

### 0.2 依赖库研究

```yaml
# environment.yml
name: mcm
channels:
  - conda-forge
  - defaults
dependencies:
  - python=3.11
  - numpy>=1.24
  - scipy>=1.10
  - pandas>=2.0
  - pyyaml>=6.0
  - pytest>=7.0
  - pip
  - pip:
    - cvxpy>=1.4
    - highspy>=1.5
```

### 0.3 NBA 公开数据源研究

| 数据类型 | 来源 | 获取方式 |
|----------|------|----------|
| 工资帽历史 | Basketball-Reference | 手动整理 CSV |
| 球员薪资 | Spotrac/Hoops Hype | 手动整理 CSV（2026-27 赛季） |
| 奢侈税规则 | NBA CBA | 硬编码规则函数 |
| 球员属性 | 模拟生成 | 基于 NBA 2K 评分范围 |

---

## Phase 1: Data Model & Contracts

### 1.1 核心数据模型

参见 [data-model.md](data-model.md) 获取完整设计。

#### 状态向量 $S_t$ 结构

```python
@dataclass
class State:
    """完整状态向量 S_t (Eq. 8)"""
    # 球员/合同组件
    roster: Dict[PlayerId, PlayerState]  # {PPS, Pot, Dur, Sal, Rem}
    
    # 资产负债表
    cash: float      # Cash_t
    debt: float      # Debt_t
    
    # 化学反应/教练
    streak: int           # Streak_t
    days_stable: int      # DaysStable_t
    win_rate_recent: float  # WinRate_recent_t
    
    # 联盟/市场
    salary_cap: float     # Cap_t
    tv_revenue: float     # TV_t
    
    # 不确定性参数
    mu_hat: np.ndarray      # hat{mu}_t
    sigma_hat: np.ndarray   # hat{sigma}_t
    rho_mu: np.ndarray      # rho_{mu,t}
    rho_sigma: np.ndarray   # rho_{sigma,t}
    
    # 时间索引
    t: int  # 当前月份
```

#### 决策变量 $\bm{x}_t$ 结构

```python
@dataclass
class Decision:
    """6 个决策模块 (Section 5)"""
    # 票务 x_tick
    p_reg: float      # 常规票价乘数
    d_sea: float      # 季票折扣
    m_prem: float     # 溢价乘数
    
    # 商品/赞助 x_merc
    p_merc: float     # 商品价格乘数
    n_spon: int       # 赞助商数量
    r_stream: float   # 流媒体费率乘数
    
    # 场馆 x_ven
    n_ads: int        # 广告位数量
    b_maint: float    # 维护预算乘数
    p_food: float     # 餐饮价格乘数
    
    # 引援 x_acq
    y_star: bool      # 明星引援 (0/1)
    r_rookie: float   # 新秀引援比例
    
    # 交易 x_trade
    n_st: int         # 短期交易数量
    n_pick_keep: int  # 保留选秀权数量
    n_pick_up: int    # 获取选秀权数量
    
    # 合同 x_cont
    y_ext: int        # 续约年数
    n_min: int        # 底薪合同数量
    r_bonus: float    # 奖金比例
```

### 1.2 API 契约

参见 [contracts/](contracts/) 目录获取完整接口定义。

#### 决策引擎主接口

```python
class NYKADMSEngine:
    """NYK-ADMS 决策引擎主类"""
    
    def __init__(self, config: EngineConfig):
        """初始化引擎"""
        pass
    
    def load_inputs(self, inputs: InputParameters) -> None:
        """加载 Table 1 必需输入参数"""
        pass
    
    def solve(self, state: State) -> SolverResult:
        """求解当前状态的最优决策"""
        pass
    
    def step(self, decision: Decision, observations: Observations) -> State:
        """执行决策并更新状态"""
        pass
    
    def run_horizon(self, initial_state: State, n_months: int) -> List[SolverResult]:
        """运行滚动窗口优化"""
        pass
```

### 1.3 公式-代码映射表

参见 [contracts/formula-mapping.md](contracts/formula-mapping.md)。

| 公式编号 | 描述 | 代码位置 | 测试文件 |
|----------|------|----------|----------|
| Eq. 1 | 胜场映射 $\text{Wins}_t = a_0 + a_1 \cdot TS_{\text{adj},t}$ | `models/performance.py::wins_from_strength()` | `tests/unit/test_performance.py` |
| Eq. 2 | PPS 公式 | `models/performance.py::compute_pps()` | `tests/unit/test_performance.py` |
| Eq. 3 | 潜力计算 | `models/performance.py::compute_potential()` | `tests/unit/test_performance.py` |
| Eq. 4 | 团队原始强度 | `models/performance.py::compute_ts_raw()` | `tests/unit/test_performance.py` |
| Eq. 5 | 化学反应系数 | `models/performance.py::compute_chemistry()` | `tests/unit/test_performance.py` |
| Eq. 6 | DRO 伤病系数 | `models/performance.py::compute_injury_dro()` | `tests/unit/test_performance.py` |
| Eq. 7 | 教练/员工效应 + 调整强度 | `models/performance.py::compute_staff_effect()`, `compute_ts_adj()` | `tests/unit/test_performance.py` |
| Eq. 8 | 现金更新 | `models/dynamics.py::update_cash()` | `tests/unit/test_dynamics.py` |
| Eq. 9 | 债务更新 | `models/dynamics.py::update_debt()` | `tests/unit/test_dynamics.py` |
| Eq. 10 | 阵容稳定天数更新 | `models/dynamics.py::update_days_stable()` | `tests/unit/test_dynamics.py` |
| Eq. 11 | 连胜/连败更新 | `models/dynamics.py::update_streak()` | `tests/unit/test_dynamics.py` |
| Eq. 12 | PPS 更新 | `models/dynamics.py::update_pps()` | `tests/unit/test_dynamics.py` |
| Eq. 13 | 潜力更新 | `models/dynamics.py::update_potential()` | `tests/unit/test_dynamics.py` |
| Eq. 14 | 耐久性更新 | `models/dynamics.py::update_durability()` | `tests/unit/test_dynamics.py` |
| Eq. 15 | 剩余合同年限更新 | `models/dynamics.py::update_remaining()` | `tests/unit/test_dynamics.py` |
| Eq. 16 | 矩基模糊集 | `scenarios/ambiguity.py::MomentAmbiguitySet` | `tests/unit/test_ambiguity.py` |
| Eq. 17 | CVaR 主约束 | `solver/constraints.py::cvar_main_constraint()` | `tests/unit/test_constraints.py` |
| Eq. 18 | CVaR 辅助约束 | `solver/constraints.py::cvar_aux_constraint()` | `tests/unit/test_constraints.py` |

### 1.4 占位符函数规范

以下函数在论文中未明确参数化，使用默认实现并标记为"可修改"：

```python
# src/models/functions.py

def f_perf(ts_adj: float, *, k: float = 1.0, x0: float = 50.0) -> float:
    """
    绩效映射函数 (Eq. 7 的一部分)
    
    # 可修改：占位符实现
    # 默认使用 logistic 函数，参数可配置
    # 论文未给出具体形式，此处采用标准 S 型曲线
    
    Args:
        ts_adj: 调整后团队强度 TS_adj,t
        k: logistic 斜率参数
        x0: logistic 中点参数
    
    Returns:
        Perf_t: 绩效值
    """
    return 1 / (1 + np.exp(-k * (ts_adj - x0)))


def f_gate(x_tick: TicketingDecision, s_sat: float, *, 
           base_revenue: float = 100_000_000) -> float:
    """
    门票收入函数 (Eq. 对应 Gate_t)
    
    # 可修改：占位符实现
    # 默认使用线性乘数模型
    
    Args:
        x_tick: 票务决策变量
        s_sat: 饱和度
        base_revenue: 基准门票收入
    
    Returns:
        Gate_t: 门票收入
    """
    price_effect = x_tick.p_reg * (1 - x_tick.d_sea) * x_tick.m_prem
    return base_revenue * s_sat * price_effect


def f_merc(x_merc: MerchDecision, s_sat: float, *,
           base_revenue: float = 50_000_000) -> float:
    """
    商品收入函数 (Eq. 对应 Merc_t)
    
    # 可修改：占位符实现
    # 默认使用线性乘数模型
    """
    return base_revenue * s_sat * x_merc.p_merc * (1 + 0.1 * x_merc.n_spon)


def g(loss: float, *, kappa: float = 0.1) -> float:
    """
    伤病损失映射函数 (Eq. 6)
    
    # 可修改：占位符实现
    # 默认使用指数衰减 g(l) = exp(-kappa * l)
    
    Args:
        loss: 伤病损失 L_inj,t
        kappa: 衰减参数
    
    Returns:
        (0, 1] 范围内的乘数
    """
    return np.exp(-kappa * loss)
```

---

## Phase 2: Implementation Tasks

将在 [tasks.md](tasks.md) 中生成详细任务分解（使用 `/speckit.tasks` 命令）。

### 高层任务概览

| Phase | 任务组 | 功能需求覆盖 | 预计工作量 |
|-------|--------|--------------|------------|
| 2.1 | 核心数据结构 | FR-A01~A06 | 4h |
| 2.2 | 状态更新方程 | FR-B01~B08 | 4h |
| 2.3 | 绩效模型 | FR-C01~C09 | 6h |
| 2.4 | 财务模型 | FR-D01~D11 | 6h |
| 2.5 | 决策变量与约束 | FR-E01~E06, FR-F01~F09 | 8h |
| 2.6 | 场景生成与 DRO | FR-G01, FR-F02 | 6h |
| 2.7 | 求解算法核心 | FR-G02~G10 | 12h |
| 2.8 | 决策引擎集成 | User Stories 1-2 | 6h |
| 2.9 | 基线与评估 | FR-H01~H06 | 4h |
| 2.10 | 输入加载与验证 | FR-I01~I13 | 4h |
| 2.11 | 测试与文档 | FR-J01~J05 | 6h |
| **合计** | | | **~66h** |

---

## Constitution Check (Post-Design)

Phase 1 设计完成后重新验证：

| 宪法原则 | 状态 | 备注 |
|----------|------|------|
| I. 论文完美复刻 | ✅ 通过 | 18 个公式全部有代码位置映射 |
| II. 测试驱动再现 | ✅ 通过 | 每个公式有对应测试文件 |
| III. 完整输入规范 | ✅ 通过 | InputParameters 类覆盖 Table 1 所有参数 |
| IV. 环境与再现栈 | ✅ 通过 | environment.yml 已定义 |
| V. 可解释输出语义 | ✅ 通过 | Decision 类 + Year-1 Action Plan 格式化 |
| 代码多文件结构 | ✅ 通过 | 13 个源文件，每个 200-500 行目标 |

---

## Next Steps

1. 运行 `/speckit.tasks` 生成详细任务分解
2. 创建 `environment.yml` 并初始化 conda 环境
3. 按 Phase 2.1 开始实现核心数据结构
4. 每个模块完成后运行对应单元测试验证公式正确性
