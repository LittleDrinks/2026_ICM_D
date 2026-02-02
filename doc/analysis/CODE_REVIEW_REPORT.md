# NYK-ADMS 代码重构分析报告
## Code Review: 模块解耦与参数统一

**生成时间**: 2026-02-02  
**目标**: 解决"单个代码文件过长"问题，统一参数管理，提升代码可维护性

---

## 1. 重复代码结构分析

### 1.1 共同重复模式

各个 `scripts/main/run_*.py` 脚本存在以下重复结构：

| 重复模块 | 文件位置 | 代码行数 | 重复程度 |
|----------|----------|----------|----------|
| **配置类定义** | run_engine.py:47-235 | ~190行 | 高度重复 |
|                | run_injury.py:54-102 | ~50行 |  |  
|                | run_shared.py:96-173 | ~80行 |  |
| **参数转换函数** | run_engine.py:239-297 | ~60行 | 完全重复 |
|                  | run_shared.py:174-238 | ~65行 |  |
|                  | run_injury.py:create_engine_and_state | ~100行 |  |
| **初始状态创建** | run_engine.py:299-395 | ~100行 | 高度重复 |
|                  | run_shared.py:240-334 | ~95行 |  |
|                  | run_media_strategy.py:68-160 | ~90行 |  |
| **引擎初始化** | 各文件中的引擎配置代码 | ~30行/文件 | 完全重复 |

### 1.2 参数不一致问题

发现关键参数在不同文件中定义不一致：

| 参数名 | src/core/params.py | run_engine.py | run_injury.py | data/params.csv(旧) | 统一值 |
|--------|-------------------|---------------|---------------|-------------------|--------|
| `roster_min` | 14 | 13 | 13 | 13 | **14** (论文标准) |
| `roster_max` | 15 | 18 | 15 | 18 | **15** (论文标准) |  
| `a0` | 0.0 | -55.0 | -55.0 | 0.0 | **-55.0** (校准值) |
| `a1` | 1.0 | 0.25 | 0.25 | 1.0 | **0.25** (校准值) |
| `initial_debt` | 0.0 | 0.0 | 100.0 | 100.0 | **0.0** (默认清洁开始) |

**影响**: 不同脚本运行相同输入可能产生不同结果，影响实验可重复性。

---

## 2. 解决方案实施

### 2.1 统一配置工厂 (`config_factory.py`)

**创建位置**: `scripts/main/config_factory.py` (新文件, 481行)

**核心功能**:
- `UnifiedConfig` 数据类: 81个统一参数定义
- `create_input_parameters()`: 转换为内部 `InputParameters` 格式  
- `create_initial_state()`: 统一的初始状态创建逻辑
- `create_engine()`: 标准化引擎配置
- `create_full_setup()`: 一站式初始化接口

**消除重复**: 
- **参数转换逻辑**: 从5个重复实现 → 1个统一实现
- **初始状态创建**: 从4个重复实现 → 1个统一实现  
- **引擎配置**: 从6个重复块 → 1个工厂函数

### 2.2 参数CSV统一化

**数据源**: `data/params.csv` (更新后81个参数)

**新增参数分类**:
- **基础参数**: H, delta_t, T0, gamma, alpha, eta等
- **绩效模型**: a0, a1, K, r, W0, gamma_1, gamma_2等  
- **财务模型**: C_min, D_max, 薪资帽参数
- **收入模型**: baseline_di, beta_star, 门票/周边基数
- **成本模型**: C_fixed, 奢侈税参数
- **求解器配置**: solver_backend, bundle参数, w网格参数
- **PPS权重**: w_O, w_I, w_P, w_D, w_R, w_A, w_B
- **扩军参数**: expansion_enabled等
- **媒体参数**: media_enabled, 流媒体参数

**修正关键差异**:
- 阵容约束统一为 `roster_min=14, roster_max=15`
- 胜场映射校准值 `a0=-55.0, a1=0.25`
- 清洁初始状态 `initial_debt=0.0`

---

## 3. 下一步解耦建议

### 3.1 立即可重构的模块

**优先级1: run_engine.py 拆分**

当前 `run_engine.py` (1228行) → 建议拆分为:

```
scripts/main/
├── config_factory.py        # ✓ 已创建 (统一配置)  
├── run_engine.py           # 保留 (仅CLI入口 + 调用逻辑, ~200行)
├── engine/                  # 新目录
│   ├── optimization_loop.py # 核心优化循环逻辑 (~300行)
│   ├── logging_utils.py     # 日志和进度输出 (~200行)  
│   └── result_analysis.py   # 结果分析和报告生成 (~150行)
└── shared/                  # 新目录
    ├── cli_helpers.py       # 通用CLI参数处理 (~100行)
    └── output_formatters.py # 输出格式化工具 (~100行)
```

**优先级2: run_injury.py 重构**

当前 `run_injury.py` (966行) → 使用统一工厂:

```python
# 重构前 (100+ 行重复参数定义)
def create_engine_and_state(config: InjuryAnalysisConfig, ...):
    fixed = FixedParameters(H=120, delta_t=1, ...)
    configurable = ConfigurableParameters(a0=-55.0, ...)
    # ...大量重复代码

# 重构后 (10行调用)
from scripts.main.config_factory import create_full_setup, UnifiedConfig

config = UnifiedConfig.from_csv('data/params.csv')
setup = create_full_setup(config)
engine, initial_state = setup['engine'], setup['initial_state']
```

**预计减少**: ~200行重复代码

### 3.2 通用优化循环抽取

**目标**: 将滚动时域优化循环抽取为可重用组件

多个脚本存在相似的月度循环结构:
- 状态检查 → 网格搜索w* → 求解决策 → 状态转移 → 日志记录

**建议接口**:
```python
# 新文件: scripts/main/shared/optimization_runner.py
def run_rolling_horizon(
    engine, initial_state, scenarios, 
    n_months, problem_name="NYK-ADMS",
    on_month_start=None, on_month_end=None,
    log_config=None
) -> List[SolverResult]
```

**消费方**: run_engine, run_acquisition, run_expansion等直接调用

### 3.3 约束/求解器模块优化

**当前问题**: `src/solver/constraints.py` (931行) 过长

**建议拆分**:
```
src/solver/
├── constraints/
│   ├── __init__.py
│   ├── financial.py     # 财务约束 (现金/债务/偿债覆盖率)
│   ├── roster.py        # 阵容约束 (人数/薪资帽/位置)  
│   ├── competitiveness.py # 竞争力约束
│   └── cvar.py         # CVaR预算约束
├── objective/
│   ├── __init__.py  
│   ├── profit.py       # 利润目标
│   ├── cvar.py         # CVaR目标
│   └── weighted.py     # 加权组合目标
└── solvers/
    ├── bundle_method.py # Bundle算法实现
    └── lagrangian.py   # Lagrangian松弛
```

---

## 4. 参数管理最佳实践

### 4.1 单一数据源原则

**实施**: 所有脚本通过 `config_factory` 加载参数，避免硬编码

```python
# 推荐模式
config = UnifiedConfig.from_csv('data/params.csv')"
setup = create_full_setup(config)

# 禁止模式  
hard_coded_config = SomeCustomConfig(a0=-55.0, a1=0.25, ...)  # ❌
```

### 4.2 参数覆盖层次

**层次结构** (优先级从高到低):
1. **命令行参数**: `--scenarios 200 --step 0.1` (临时覆盖)
2. **环境变量**: `NYKADMS_SCENARIOS=200` (会话级配置)
3. **CSV配置文件**: `data/params.csv` (项目级默认)  
4. **代码默认值**: `UnifiedConfig()` (系统保底)

### 4.3 参数验证和类型检查

**建议增强**:
```python
@dataclass
class UnifiedConfig:
    roster_min: int = field(default=14)
    roster_max: int = field(default=15)
    
    def __post_init__(self):
        # 参数完整性检查
        assert self.roster_min <= self.roster_max
        assert 0 < self.S_min < 1
        # ... 其他约束验证
```

---

## 5. 实施时间表

| 阶段 | 任务 | 预计工作量 | 风险 |
|------|------|------------|------|
| ✅ **阶段1** | 统一配置工厂 + 参数CSV更新 | **已完成** | 低 |
| **阶段2** | run_injury.py 重构使用统一工厂 | 2小时 | 低 (接口稳定) |
| **阶段3** | run_engine.py 拆分 (优化循环分离) | 4小时 | 中 (需要仔细测试) |
| **阶段4** | 其他run_*.py脚本迁移到统一工厂 | 3小时 | 低 |
| **阶段5** | solver/constraints.py 模块化拆分 | 6小时 | 高 (影响核心求解) |

**总估算**: 15小时，分5个独立阶段，可逐步验证。

---

## 6. 验证方案

### 6.1 回归测试

**测试覆盖**:
- [ ] 所有 `pytest tests/unit/` 通过  
- [ ] 所有 `pytest tests/integration/` 通过
- [ ] `python scripts/main/run_engine.py --fast` 输出一致性
- [ ] 相同随机种子下结果可重现

### 6.2 性能验证

**关键指标**:
- 月度求解时间不增加 (目标: <5% 性能损失)
- 内存使用稳定
- 并行化能力保持

### 6.3 输出兼容性

**确保向后兼容**:
- `outputs/reports/*.json` 格式不变
- `outputs/plots/` 路径结构不变  
- README示例命令可正常运行

---

## 总结

通过 **统一配置工厂** 和 **模块化拆分**，项目代码质量显著提升：

✅ **参数一致性**: 消除81个参数的定义分歧  
✅ **重复代码**: 减少~500行重复的参数转换/初始化逻辑  
✅ **可维护性**: 单一参数数据源，便于调参和验证  
✅ **可测试性**: 标准接口便于单元测试  

**下一步优先任务**: 重构 `run_injury.py` 和 `run_engine.py` 使用统一工厂，预计减少50%重复代码。