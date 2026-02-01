# Research: 公式实现对齐修复

**Date**: 2026-02-01  
**Status**: Completed  

---

## 研究任务

### 1. 收入链路断裂 (I1: Eq.22-25)

**问题定位**:
- [finance.py](../../src/models/finance.py#L178): `compute_total_revenue()` 在 `s_sat=None` 时使用 `state.market.market_saturation` 而非从 `wins` 计算
- 调用方 `engine.py` 和 `objective.py` 未传入正确的 `wins`

**研究结论**:
- **Decision**: 修改函数签名，使 `wins` 成为必需参数，内部调用 `compute_saturation(wins)` 计算 `s_sat`
- **Rationale**: 论文 Eq.25 明确要求 `S_{sat}(Wins_t)` 是胜场的函数，不应从状态直接读取
- **Alternatives Rejected**: 
  - 保持可选参数方案：调用方可能忘记传入，导致链路仍断裂
  - 在 engine 层统一计算：违反单一职责原则

**实现方案**:
```python
def compute_total_revenue(
    state: State,
    decision: Decision,
    wins: float,  # 变为必需参数
    *,
    m_macro: float = 1.0,
    include_extensions: bool = False,
) -> float:
    # 链路修复：从 wins 计算饱和度
    s_sat = compute_saturation(wins)
    # ... 其余逻辑不变
```

---

### 2. 目标函数时域累积 (I2: Eq.30)

**问题定位**:
- [objective.py](../../src/solver/objective.py#L178-L220): `compute_objective()` 只计算单期加权值，缺少 `Σγ^t` 累积
- 终端价值折现公式错误，使用 `/ remaining_horizon` 而非正确的折现因子

**研究结论**:
- **Decision**: 将目标函数拆分为单期计算和多期累积两个函数
- **Rationale**: 当前结构不支持多期累积，需要引擎层传入完整状态轨迹
- **Implementation**: 
  - 新增 `compute_cumulative_objective()` 函数处理多期累积
  - 修复终端价值使用 Gordon Growth Model

**终端价值公式** (Clarification: 使用 NPV 求和):
```python
def compute_terminal_value_npv(
    roster: Dict[str, PlayerState],
    wacc: float = 0.10,
) -> float:
    """
    Eq. 29: Val_{long,H} = Σ_{i ∈ I_H} NPV_H(i)
    
    球员 NPV = 剩余合同年 × 预期年化贡献价值
    """
    total_npv = 0.0
    for player in roster.values():
        years = player.remaining_years
        annual_value = player.pps * 0.1  # 简化估算
        for y in range(years):
            total_npv += annual_value / (1 + wacc) ** y
    return total_npv
```

---

### 3. CVaR 约束未接入 (I3: Eq.32-33)

**问题定位**:
- [constraints.py](../../src/solver/constraints.py#L95-L161): `cvar_budget_constraint()` 函数存在但未被调用
- [constraints.py](../../src/solver/constraints.py#L327-L367): `build_all_constraints()` 未包含 CVaR 约束
- [cvxpy_solver.py](../../src/solver/cvxpy_solver.py): CVXPY 问题未添加 CVaR 约束

**研究结论**:
- **Decision**: 在 `build_all_constraints()` 中添加 CVaR 约束调用，并在 CVXPY 求解器中集成
- **Rationale**: CVaR 约束是论文风险控制的核心机制
- **Dependencies**: 需要场景耐久性数据 `durability_scenarios`

**集成方案**:
```python
# 在 build_all_constraints() 中添加:
cvar_result = cvar_budget_constraint(
    roster_salaries=np.array([p.salary for p in state.roster.values()]),
    durability_scenarios=scenario_set.get_durability_matrix(),
    alpha=params.alpha,
    eta=params.eta,
    cap=state.finance.salary_cap,
)
violations['cvar_budget'] = max(0, -cvar_result.budget_slack)
```

---

### 4. DRO 模糊集未传递 (I4: Eq.17)

**问题定位**:
- [engine.py](../../src/engine/engine.py): `NYKADMSEngine` 未创建 `MomentAmbiguitySet`
- [performance.py](../../src/models/performance.py#L142): `compute_injury_dro()` 有 `ambiguity_set` 参数但始终为 `None`

**研究结论**:
- **Decision**: 在引擎初始化时创建 `MomentAmbiguitySet`，并在每次 DRO 计算时传递
- **Rationale**: DRO 是论文的核心理论贡献
- **Ambiguity Set Parameters**: 
  - `mu_bar`: 伤病率均值估的矩约束
  - `sigma_bar`: 标准差的矩约束
  - `rho_mu`, `rho_sigma`: 置信半径

**实现方案**:
```python
class NYKADMSEngine:
    def __init__(self, config: EngineConfig):
        # ... 现有初始化
        self.ambiguity_set = MomentAmbiguitySet(
            mu_bar=config.injury_mu_bar,
            sigma_bar=config.injury_sigma_bar,
            rho_mu=config.injury_rho_mu,
            rho_sigma=config.injury_rho_sigma,
        )
    
    def _compute_performance(self, state, scenario):
        injury_dro = compute_injury_dro(
            roster=state.roster,
            scenario_injury_rates=scenario.injury_rates,
            ambiguity_set=self.ambiguity_set if self.config.use_dro else None,
        )
```

---

### 5. 竞争力计算硬编码 (I5: build_all_constraints)

**问题定位**:
- [constraints.py](../../src/solver/constraints.py#L352-L356): `compute_ts_adj(ts_raw, chem, 1.0, 1.0)` 硬编码 `injury_dro=1.0`, `staff_effect=1.0`

**研究结论**:
- **Decision**: 调用完整链路 `Eq.15→16→17→18→19→3→22`
- **Rationale**: 硬编码使得 DRO 和员工效应完全失效

**修复方案**:
```python
# 在 build_all_constraints() 中:
ts_raw = compute_ts_raw(state.roster)
chem = compute_chemistry(state.chemistry)
injury_dro = compute_injury_dro(
    roster=state.roster,
    scenario_injury_rates=scenario_set.get_injury_rates(),
    ambiguity_set=ambiguity_set,  # 需要参数传入
)
staff = compute_staff_effect(
    coach_score=state.coach.score,
    win_rate_recent=state.chemistry.win_rate_recent,
    e_staff=decision.contract.e_staff if hasattr(decision.contract, 'e_staff') else 10.0,
)
ts_adj = compute_ts_adj(ts_raw, chem, injury_dro, staff)
wins = wins_from_strength(ts_adj)
competitiveness = compute_competitiveness(wins)
```

---

### 6. PPS 权重硬编码 (II1: Eq.13)

**问题定位**:
- [performance.py](../../src/models/performance.py#L37-L45): 默认权重硬编码在函数内部
- 球员 7 属性 `(O,I,P,D,R,A,B)` 从 `player.pps` 推导而非输入

**研究结论**:
- **Decision**: PlayerState 扩展 7 个 Optional 属性字段，使用回退逻辑兼容旧数据
- **Rationale**: 论文 Table 1 明确要求这些属性作为输入
- **Backward Compatibility**: 缺失属性时使用现有 `pps` 字段 + 警告日志

**PlayerState 扩展**:
```python
@dataclass
class PlayerState:
    # 现有字段
    player_id: str
    name: str
    salary: float
    pps: float  # 保留用于回退
    # ...
    
    # 新增 Optional 属性 (FR-B01)
    offense: Optional[float] = None
    impact: Optional[float] = None
    playmaking: Optional[float] = None
    defense: Optional[float] = None
    rebounding: Optional[float] = None
    athleticism: Optional[float] = None
    brand: Optional[float] = None
    expected_minutes: Optional[float] = None
```

---

### 7. 续约逻辑断裂 (II2: dynamics.py)

**问题定位**:
- [dynamics.py](../../src/models/dynamics.py#L252): `player_id in []` 永远为 `False`，续约逻辑从不执行

**研究结论**:
- **Decision**: 扩展 `ContractDecision` 增加 `extension_targets: List[str]`
- **Rationale**: 需要明确指定续约目标球员

**ContractDecision 扩展**:
```python
@dataclass
class ContractDecision:
    y_ext: int = 0         # 续约年数
    n_min: int = 0         # 底薪签约数
    r_bonus: float = 0.0   # 签约奖金比例
    
    # 新增字段 (FR-C05)
    extension_targets: List[str] = field(default_factory=list)
```

**修复 step_state()**:
```python
# 替换:
extended_years=decision.contract.y_ext if player_id in [] else 0

# 为:
extended_years=decision.contract.y_ext if player_id in decision.contract.extension_targets else 0
```

---

### 8. 阵容转移规则 (II3: step_state)

**问题定位**:
- `step_state()` 仅更新 `roster_changes` 计数器，不实际执行阵容变更
- 决策变量 `y_star`, `n_st`, `n_min` 未触发阵容添加/移除

**研究结论**:
- **Decision**: 新建 `RosterTransition` 类封装阵容变更逻辑
- **Rationale**: 阵容变更逻辑复杂，需要独立模块
- **Player Generation**: 根据薪资水平 + 位置分布生成新球员属性

**RosterTransition API**:
```python
class RosterTransition:
    @staticmethod
    def apply_acquisition(decision: AcquisitionDecision, roster: Dict, generator: PlayerGenerator) -> Dict:
        """引援：添加明星球员或新秀"""
        
    @staticmethod
    def apply_trade(decision: TradeDecision, roster: Dict, generator: PlayerGenerator) -> Dict:
        """交易：移除球员并添加换入球员"""
        
    @staticmethod
    def apply_contract_extension(decision: ContractDecision, roster: Dict) -> Dict:
        """续约：延长目标球员合同"""
        
    @staticmethod
    def apply_minimum_signing(decision: ContractDecision, roster: Dict, generator: PlayerGenerator) -> Dict:
        """底薪签约：添加底薪球员"""
```

**PlayerGenerator** (Clarification: 参数化模拟生成):
```python
class PlayerGenerator:
    def generate(self, salary: float, position: str) -> PlayerState:
        """
        根据薪资水平和位置生成球员属性
        
        薪资映射:
        - $30M+: 明星级 (PPS 75-90)
        - $15-30M: 首发级 (PPS 60-75)
        - $5-15M: 轮换级 (PPS 45-60)
        - <$5M: 替补级 (PPS 30-45)
        
        位置调整:
        - Guard: 高 playmaking, athleticism
        - Forward: 均衡型
        - Center: 高 rebounding, defense
        """
```

---

### 9. Bundle Method 未调用可行性恢复 (II4)

**问题定位**:
- [bundle.py](../../src/solver/bundle.py): `feasibility_pump()` 和 `fix_integer_solution()` 定义但未被 `solve()` 调用

**研究结论**:
- **Decision**: 在 `solve()` 最后调用 `fix_integer_solution()` 作为后处理
- **Rationale**: 确保整数决策变量可行

**实现方案**:
```python
def solve(self, ...) -> BundleResult:
    # ... 现有求解逻辑
    
    # 整数修复后处理 (FR-D02)
    if self.config.fix_integers:
        solution = self.fix_integer_solution(solution)
    
    return result
```

---

### 10. 抽象函数可配置接口 (III1)

**问题定位**:
- `f_gate`, `f_merc`, `f_perf`, `g` 使用硬编码 logistic/线性形式

**研究结论**:
- **Decision**: 保持当前实现作为默认，增加可配置接口
- **Rationale**: 允许用户通过配置替换函数实现
- **Priority**: P3，作为扩展功能

**函数注册机制**:
```python
# src/models/functions.py
from typing import Callable, Dict

_FUNCTION_REGISTRY: Dict[str, Callable] = {}

def register_function(name: str, func: Callable):
    """注册自定义函数"""
    _FUNCTION_REGISTRY[name] = func

def get_function(name: str, default: Callable) -> Callable:
    """获取函数，若未注册则返回默认值"""
    return _FUNCTION_REGISTRY.get(name, default)

# 默认实现
def default_f_gate(x_tick: float, s_sat: float) -> float:
    """默认门票收入函数 (logistic)"""
    return x_tick * s_sat

def default_f_perf(ts_adj: float) -> float:
    """默认绩效函数 (logistic)"""
    return 1.0 / (1.0 + np.exp(-0.05 * (ts_adj - 50)))
```

---

## 技术最佳实践

### CVXPY 约束构建

- 使用 disciplined convex programming (DCP) 规则
- CVaR 辅助变量需要非负约束
- 影子价格通过 `constraint.dual_value` 提取

### 向后兼容策略

1. 新字段使用 `Optional[T] = None`
2. 缺失时使用回退逻辑并记录警告
3. 数据加载器自动填充默认值

### 测试策略

- 每个修复点对应一个单元测试
- 链路测试验证端到端数据流
- 回归测试确保现有功能不受影响

---

## 依赖关系图

```
Phase A (链路修复)
├── FR-A01, FR-A02: 收入链路
│   └── 依赖: compute_saturation()
├── FR-A03, FR-A04: 目标函数
│   └── 依赖: 终端价值 NPV
├── FR-A05, FR-A06: CVaR 接入
│   └── 依赖: scenario_set.get_durability_matrix()
├── FR-A07: DRO 传递
│   └── 依赖: MomentAmbiguitySet
└── FR-A08: 竞争力链路
    └── 依赖: FR-A07 (DRO)

Phase B (参数化修复)
├── FR-B01, FR-B02: PPS 属性
│   └── 依赖: PlayerState 扩展
├── FR-B03, FR-B04: expected_minutes
│   └── 依赖: PlayerState 扩展
└── FR-B05: FCF = NPV
    └── 依赖: FR-A04

Phase C (阵容动态)
├── FR-C01: RosterTransition
├── FR-C02, FR-C03: 引援/交易
│   └── 依赖: PlayerGenerator (FR-C07)
├── FR-C04: 续约
│   └── 依赖: ContractDecision 扩展 (FR-C05)
└── FR-C06: step_state 集成
    └── 依赖: FR-C01 ~ FR-C05

Phase D, E (低优先级)
├── FR-D01, FR-D02: Bundle 可行性
└── FR-E01, FR-E02: 函数接口
```

---

## 总结

所有 "NEEDS CLARIFICATION" 项已在 spec.md Clarifications 部分解决：
1. 新球员生成 → 参数化模拟
2. 抽象函数 → 保持占位 + 可配置接口
3. 向后兼容 → 宽松模式 (Optional + 默认值)
4. FCF 计算 → NPV 求和项

研究完成，可进入 Phase 1 设计。
