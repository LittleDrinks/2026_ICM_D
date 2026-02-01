# NYK-ADMS: 纽约尼克斯自适应决策管理系统

基于 Rolling-Horizon Stochastic Mixed-Integer Programming (RH-SMIP) 的 NBA 球队决策优化系统。

## 论文实现

本项目 1:1 实现论文中的所有公式和算法：

### 核心公式

| 公式 | 描述 | 实现位置 |
|------|------|----------|
| Eq. 1 | 球队实力 → 胜场 | `src/models/performance.py` |
| Eq. 2 | 球员 PPS 计算 | `src/models/performance.py` |
| Eq. 3 | 潜力衰减模型 | `src/models/performance.py` |
| Eq. 4 | 原始球队实力 | `src/models/performance.py` |
| Eq. 5 | 化学反应因子 | `src/models/performance.py` |
| Eq. 6 | DRO 伤病调整 | `src/models/performance.py` |
| Eq. 7 | 调整后球队实力 | `src/models/performance.py` |
| Eq. 8-15 | 状态动态方程 | `src/models/dynamics.py` |
| Eq. 16 | Moment-Based 模糊集 | `src/scenarios/ambiguity.py` |
| Eq. 17-18 | CVaR 约束 | `src/solver/constraints.py` |

### 功能需求

- **FR-A**: 固定参数 (H=120月, α=0.95, η=0.25)
- **FR-B**: 决策变量 (票价、商业、场馆、阵容)
- **FR-C**: 收入模型 (门票、周边、赞助、场馆)
- **FR-D**: 成本模型 (薪资、运营、奢侈税)
- **FR-E**: 不确定性建模 (场景生成、DRO)
- **FR-F**: 约束条件 (薪资帽、阵容、债务)
- **FR-G**: 目标函数 (w*E[Profit] + (1-w)*CVaR)
- **FR-H**: 基线对比 (B1, B2, B3)

## 项目结构

```
main/
├── src/
│   ├── core/           # 核心类型和状态定义
│   │   ├── types.py    # 决策变量、枚举
│   │   ├── state.py    # 状态向量
│   │   └── params.py   # 输入参数
│   ├── models/         # 数学模型
│   │   ├── performance.py  # Eq. 1-7
│   │   ├── dynamics.py     # Eq. 8-15
│   │   ├── finance.py      # 财务模型
│   │   └── functions.py    # 可修改函数
│   ├── scenarios/      # 场景和不确定性
│   │   ├── ambiguity.py    # Eq. 16 模糊集
│   │   └── generator.py    # 场景生成
│   ├── solver/         # 求解器
│   │   ├── constraints.py  # Eq. 17-18, FR-F
│   │   ├── objective.py    # 目标函数
│   │   └── bundle.py       # Proximal Bundle 方法
│   ├── engine/         # 主引擎
│   │   ├── engine.py       # NYKADMSEngine
│   │   ├── inputs.py       # 输入加载
│   │   └── output.py       # 输出格式
│   ├── baselines/      # 基线策略
│   │   ├── greedy_win.py   # B1: w=0
│   │   ├── profit_first.py # B2: w=1
│   │   ├── deterministic.py # B3: 无 DRO
│   │   └── metrics.py      # M1, M2, M3
│   ├── data/           # 数据
│   │   ├── mock/           # 模拟数据
│   │   ├── loaders/        # 数据加载器
│   │   └── config/         # 配置文件
│   └── utils/          # 工具
├── tests/              # 测试
│   ├── unit/           # 单元测试
│   └── integration/    # 集成测试
├── docs/               # 文档
├── main.py             # 主入口
├── environment.yml     # Conda 环境
└── pyproject.toml      # 项目配置
```

## 安装

### 使用 Conda (推荐)

```bash
# 创建环境
conda env create -f environment.yml

# 激活环境
conda activate nyk-adms
```

### 使用 pip

```bash
pip install -e .
```

## 使用方法

### 基本运行

```bash
# 默认配置运行 12 个月
python main.py

# 指定配置和月数
python main.py --config config.yaml --months 24

# 使用更多场景
python main.py --scenarios 500

# 详细输出
python main.py --verbose
```

### 基线对比

```bash
# 与 B1, B2, B3 基线对比
python main.py --compare
```

### 编程接口

```python
from src.engine import create_engine, load_inputs
from src.data import load_parameters

# 加载参数
params = load_parameters("config.yaml")

# 创建引擎
engine = create_engine(params)

# 运行优化
initial_state = load_inputs("initial_state.yaml")
scenarios = engine.generate_scenarios()
results = engine.run_horizon(initial_state, scenarios, n_months=12)

# 获取第一年行动计划
plan = engine.get_year1_plan(results)
print(plan.to_markdown())
```

## 测试

```bash
# 运行所有测试
pytest tests/

# 运行单元测试
pytest tests/unit/

# 运行特定测试
pytest tests/unit/test_performance.py -v

# 覆盖率报告
pytest --cov=src tests/
```

## 关键参数

| 参数 | 值 | 描述 |
|------|-----|------|
| H | 120 | 计划周期 (月) |
| Δt | 1 | 决策间隔 (月) |
| α | 0.95 | CVaR 置信水平 |
| η | 0.25 | 模糊集半径 |
| T₀ | 24 | 锦标赛窗口 (月) |
| S^min | 0.48 | 最低竞争力 |
| \|Ω\| | 100 | 默认场景数 |

## w* 网格搜索

w* ∈ {0, 0.05, 0.10, ..., 0.95, 1.0}

对每个 w 值运行完整的 RH-SMIP 求解，选择使目标函数最大的 w*。

## 输出示例

```
========================================
NYK-ADMS 第一年行动计划
========================================

## 财务预测
- 期望利润: $156.3M
- CVaR (α=0.95): $128.7M
- 胜场目标: 47 场

## 关键行动
1. 签约 OG Anunoby (4年/$152M)
2. 场馆升级 Level 2
3. 票价调整: +5%
4. 新增赞助商: 3 个

## 月度决策摘要
| 月份 | 票价 | 赞助商 | 阵容变动 |
|------|------|--------|----------|
| 1    | 1.05 | +1     | -        |
| 2    | 1.05 | -      | 签约 1 人 |
...
```

## 许可证

MIT License

## 引用

如使用本项目，请引用原论文。
