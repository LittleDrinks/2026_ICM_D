# Quickstart: NYK-ADMS 决策引擎快速启动

**Feature Branch**: `001-nyk-adms-model`  
**Date**: 2026-02-01

---

## 前置条件

- Python 3.11+
- Conda 或 pip 环境管理器
- Git

---

## 1. 环境设置

### 使用 Conda（推荐）

```bash
# 克隆仓库
git clone <repo-url>
cd main

# 创建环境
conda env create -f environment.yml
conda activate mcm

# 验证安装
python -c "import cvxpy; import highspy; print('OK')"
```

### 使用 pip

```bash
# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
.venv\Scripts\activate     # Windows

# 安装依赖
pip install -r requirements.txt
```

---

## 2. 项目结构

```text
main/
├── src/                    # 源代码
│   ├── core/               # 核心数据结构
│   ├── models/             # 绩效/财务模型
│   ├── scenarios/          # 场景生成
│   ├── solver/             # 优化求解器
│   ├── engine/             # 决策引擎
│   └── baselines/          # 基线对比
├── tests/                  # 测试
│   ├── unit/               # 单元测试
│   └── integration/        # 集成测试
├── data/                   # 数据文件
│   └── config/             # 配置文件
├── docs/                   # 文档
└── specs/                  # 规格说明
```

---

## 3. 快速运行

### 3.1 运行单元测试

```bash
# 运行所有单元测试
pytest tests/unit/ -v

# 运行特定公式测试
pytest tests/unit/test_performance.py::test_eq2_pps -v
```

### 3.2 运行决策引擎

```python
from src.engine import NYKADMSEngine
from src.engine.inputs import InputParameters

# 加载配置
config = InputParameters.from_yaml("data/config/defaults.yaml")

# 初始化引擎
engine = NYKADMSEngine(config)

# 加载初始状态（模拟数据）
state = engine.create_initial_state()

# 求解第一个月
result = engine.solve(state)

# 查看决策
print(result.decision)
print(f"目标函数值: {result.objective_value:.2f}M")
```

### 3.3 运行滚动窗口优化

```python
# 运行 12 个月（第一年）
results = engine.run_horizon(state, n_months=12)

# 生成 Year-1 Action Plan
plan = engine.generate_action_plan(results)
print(plan.to_markdown())
```

### 3.4 运行基线对比

```bash
# 运行所有基线对比
python -m src.baselines.run_comparison

# 输出
#   B1 (Greedy Win):     M1=X.XXM, M2=X.XX%, M3=X
#   B2 (Profit First):   M1=X.XXM, M2=X.XX%, M3=X
#   B3 (Deterministic):  M1=X.XXM, M2=X.XX%, M3=X
#   NYK-ADMS:            M1=X.XXM, M2=X.XX%, M3=X
```

---

## 4. 配置说明

### 4.1 主配置文件

`data/config/defaults.yaml`:

```yaml
# 时间范围
fixed:
  H: 120              # 规划期限（月）
  T0: 24              # 竞争力窗口（月）
  alpha: 0.95         # CVaR 置信水平
  eta: 0.25           # 风险预算
  S_min: 0.48         # 最低竞争力阈值

# 可配置参数
configurable:
  n_scenarios: 100    # 场景数量
  random_seed: 42     # 随机种子
  bundle_max_iter: 100

# 初始状态
initial:
  initial_cash: 50.0  # 初始现金 ($M)
  initial_debt: 100.0 # 初始债务 ($M)
  cap_2026: 140.0     # 2025-26 工资帽 ($M)
```

### 4.2 环境变量

```bash
# 可选：设置求解器
export CVXPY_SOLVER=HIGHS

# 可选：日志级别
export LOG_LEVEL=DEBUG
```

---

## 5. 常见问题

### Q1: HiGHS 安装失败

```bash
# 尝试从 conda-forge 安装
conda install -c conda-forge highs

# 或使用 pip
pip install highspy
```

### Q2: 求解超时

```yaml
# 在配置中调整
configurable:
  bundle_max_iter: 50   # 减少迭代次数
  n_scenarios: 50       # 减少场景数
```

### Q3: 内存不足

```yaml
# 减少场景数
configurable:
  n_scenarios: 30
```

---

## 6. 开发工作流

### 6.1 添加新公式

1. 查阅 `specs/001-nyk-adms-model/contracts/formula-mapping.md`
2. 在对应文件实现公式
3. 添加公式注释引用
4. 编写单元测试
5. 更新映射表状态

### 6.2 运行代码检查

```bash
# 类型检查
mypy src/

# 代码风格
ruff check src/

# 测试覆盖率
pytest --cov=src tests/
```

---

## 7. 联系方式

如有问题，请参阅：
- [规格说明](specs/001-nyk-adms-model/spec.md)
- [实现计划](specs/001-nyk-adms-model/plan.md)
- [公式映射表](specs/001-nyk-adms-model/contracts/formula-mapping.md)
