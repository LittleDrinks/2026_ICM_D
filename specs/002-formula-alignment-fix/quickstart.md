# Quickstart: 公式实现对齐修复

**Date**: 2026-02-01  
**Feature**: 002-formula-alignment-fix  

---

## 快速验证清单

完成本功能后，运行以下验证步骤确认修复生效：

### 1. 环境准备

```powershell
# 激活 conda 环境
conda activate mcm

# 安装依赖
pip install -e .
```

### 2. 运行单元测试

```powershell
# 所有单元测试
pytest tests/unit/ -v

# 特定修复模块测试
pytest tests/unit/test_finance.py::test_revenue_chain -v
pytest tests/unit/test_performance.py::test_pps_with_attributes -v
pytest tests/unit/test_constraints.py::test_cvar_budget_integration -v
pytest tests/unit/test_dynamics.py::test_extension_logic -v
```

### 3. 运行集成测试

```powershell
# 端到端测试
pytest tests/integration/ -v

# 基线对比测试
pytest tests/integration/test_baselines.py -v
```

### 4. 验证收入链路 (SC-001)

```python
# 在 Python 交互环境中运行
from src.models.finance import compute_total_revenue, compute_saturation
from src.core.state import create_test_state

state = create_test_state()
decision = create_test_decision()

# 验证：不同胜场产生不同收入
for ts_adj in [40, 50, 60, 70]:
    wins = 0.82 * ts_adj  # Eq. 3 简化
    s_sat = compute_saturation(wins)
    rev = compute_total_revenue(state, decision, wins)
    print(f"TS_adj={ts_adj}, Wins={wins:.1f}, S_sat={s_sat:.3f}, Rev={rev:.2f}")

# 预期: 收入随 TS_adj 单调递增
```

### 5. 验证 DRO 效果 (SC-003)

```python
from src.models.performance import compute_injury_dro
from src.scenarios.ambiguity import MomentAmbiguitySet

roster = load_test_roster()
scenario_rates = {"player_001": 0.1}

# 无 DRO
coef_normal = compute_injury_dro(roster, scenario_rates)
print(f"Normal: {coef_normal:.4f}")

# 有 DRO
ambiguity_set = MomentAmbiguitySet(0.1, 0.05, 0.02, 0.01)
coef_dro = compute_injury_dro(roster, scenario_rates, ambiguity_set=ambiguity_set)
print(f"DRO: {coef_dro:.4f}")

# 预期: coef_dro <= coef_normal
assert coef_dro <= coef_normal, "DRO 应更保守"
```

### 6. 验证 CVaR 约束接入 (SC-004)

```python
from src.solver.constraints import build_all_constraints

state = create_test_state()
decision = create_test_decision()
scenario_set = create_test_scenarios()
profit_scenarios = compute_profits(state, decision, scenario_set)
params = get_fixed_params()

violations = build_all_constraints(state, decision, scenario_set, profit_scenarios, params)

# 验证 CVaR 约束存在
assert 'cvar_budget' in violations, "CVaR 约束应已接入"
print(f"CVaR budget violation: {violations['cvar_budget']:.4f}")
```

### 7. 验证阵容转移 (SC-007, SC-008)

```python
from src.utils.roster_transition import RosterTransition, PlayerGenerator, apply_all_roster_changes
from src.core.types import AcquisitionDecision, ContractDecision

roster = create_test_roster(14)
generator = PlayerGenerator()

# 验证引援
decision = AcquisitionDecision(y_star=1)
new_roster, change = RosterTransition.apply_acquisition(decision, roster, generator)
assert len(new_roster) == 15, "引援应添加一人"
print(f"Added: {change.added}")

# 验证续约
roster = {"p1": create_player(remaining_years=1)}
decision = ContractDecision(y_ext=3, extension_targets=["p1"])
new_roster, change = RosterTransition.apply_contract_extension(decision, roster)
assert new_roster["p1"].remaining_years == 4, "续约应增加年限"
print(f"Extended: {change.extended}")

# 验证裁员死钱
roster = create_test_roster(15)
decision = ContractDecision(n_waive=1)
new_roster, _, dead_money = apply_all_roster_changes(roster, decision)
assert len(new_roster) == 14
assert len(dead_money) == 1
```

### 8. 运行完整引擎

```powershell
# 运行引擎演示
python run_engine.py --months 12 --use_dro True

# 检查输出
# - 目标函数值应包含多期累积
# - CVaR 诊断信息应存在
# - 阵容变更应反映在状态中
```

---

## 预期输出示例

### 收入链路测试

```
TS_adj=40, Wins=32.8, S_sat=0.224, Rev=8.45
TS_adj=50, Wins=41.0, S_sat=0.500, Rev=12.67
TS_adj=60, Wins=49.2, S_sat=0.776, Rev=16.89
TS_adj=70, Wins=57.4, S_sat=0.918, Rev=20.12
✓ 收入单调递增
```

### DRO 对比测试

```
Normal injury coefficient: 0.9512
DRO injury coefficient: 0.9234
✓ DRO 更保守 (差异: 2.78%)
```

### CVaR 约束测试

```
CVaR budget violation: 0.0000
CVaR activation rate: 0.15
λ_CVaR shadow price: 0.234
✓ CVaR 约束已接入
```

---

## 故障排查

### 问题: ImportError

```
解决: 确保从项目根目录运行，或添加 src 到 PYTHONPATH
```

### 问题: 测试失败

```
1. 检查是否在正确分支: git branch
2. 检查是否有未提交的修改: git status
3. 查看详细错误: pytest -v --tb=long
```

### 问题: DRO 计算超时

```
解决: 减少采样数量
ambiguity_set.worst_case_expectation(g, n_samples=200)
```

---

## 成功标准检查表

- [ ] SC-001: 收入链路测试通过
- [ ] SC-002: 目标函数累积测试通过
- [ ] SC-003: DRO 效果测试通过
- [ ] SC-004: CVaR 约束测试通过
- [ ] SC-005: 竞争力测试通过
- [ ] SC-006: PPS 属性测试通过
- [ ] SC-007: 阵容转移测试通过
- [ ] SC-008: 续约测试通过
- [ ] SC-009: 所有单元测试通过
- [ ] SC-010: 所有集成测试通过
