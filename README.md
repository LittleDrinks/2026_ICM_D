# NYK-ADMS: 纽约尼克斯自适应决策管理系统

基于 Rolling-Horizon Stochastic Mixed-Integer Programming (RH-SMIP) 的 NBA 球队决策优化系统。

## 论文实现

本项目 1:1 实现论文中的所有公式和算法：

### 核心公式

| 公式 | 描述 | 实现位置 |
|------|------|----------|
| Eq. 1 | 权重校准 | `src/solver/calibration.py` |
| Eq. 2 | 竞争力下限 | `src/solver/objective.py` |
| Eq. 3 | 胜场映射 | `src/models/performance.py` |
| Eq. 4 | 状态向量定义 | `src/core/state.py` |
| Eq. 5-12 | 状态动态方程 | `src/models/dynamics.py` |
| Eq. 13-19 | 绩效模型 | `src/models/performance.py` |
| Eq. 20-29 | 财务模型 | `src/models/finance.py` |
| Eq. 30 | 目标函数 | `src/solver/objective.py` |
| Eq. 31 | Moment-Based 模糊集 | `src/scenarios/ambiguity.py` |
| Eq. 32-33 | CVaR 约束 | `src/solver/constraints.py` |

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
│   │   ├── performance.py  # Eq. 13-19
│   │   ├── dynamics.py     # Eq. 5-12
│   │   ├── finance.py      # 财务模型
│   │   └── functions.py    # 可修改函数
│   ├── scenarios/      # 场景和不确定性
│   │   ├── ambiguity.py    # Eq. 31 模糊集
│   │   └── generator.py    # 场景生成
│   ├── solver/         # 求解器
│   │   ├── constraints.py  # Eq. 32-33, FR-F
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
├── doc/                # 文档和参考资料
│   └── legacy/         # 历史文件归档
├── scripts/            # 工具脚本
│   └── dev/            # 开发工具
├── run_engine.py       # 主运行入口
├── run_acquisition.py  # 球员获取策略
├── environment.yml     # Conda 环境
└── pyproject.toml      # 项目配置
```

## 命令行参数

| 参数 | 简写 | 说明 | 默认值 |
|------|------|------|--------|
| `--months` | `-m` | 运行月数 | 12 |
| `--scenarios` | `-s` | 场景数量 | 100 |
| `--fast` | - | 快速模式（3个w值，10场景，<1分钟） | - |

### 快速开始

```bash
conda activate mcm
python run_engine.py --fast           # 快速模式，<1分钟
python run_engine.py --months 6       # 运行6个月
python run_engine.py --scenarios 200  # 使用200个场景
```

### 球员获取策略 (US1-US3)

运行球员获取策略决策引擎，输出 JSON 与 HTML 报告：

```bash
# 使用 demo 数据运行
python run_acquisition.py --demo

# 使用真实数据运行  
python run_acquisition.py --data data/real

# 覆盖 w* 权重
python run_acquisition.py --demo --w 0.7

# 查看详细日志
python run_acquisition.py --demo --verbose
```

**输出文件**:
- `outputs/reports/acquisition_strategy.json` - 决策变量与影响数据
- `outputs/reports/acquisition_strategy.html` - 可视化报告（包含表格与图表）

**Mock 数据说明**: demo 数据位于 `data/demo/`，字段格式已对齐真实数据要求（T027-T028）。详见 [data/demo/README.md](data/demo/README.md)。

---

### Task 5: 球员伤病影响分析

运行核心球员伤病影响量化分析（论文 T5.tex 实现）：

```bash
# 列出可分析的球员
python scripts/main/run_injury.py --list

# 分析 Brunson 轻伤
python scripts/main/run_injury.py --player P01 --severity light

# 分析所有三种伤病场景
python scripts/main/run_injury.py --player P01 --all

# 生成完整报告（含图表）
python scripts/main/run_injury.py --player P01 --all --report

# 分析 Towns 伤病（静默模式）
python scripts/main/run_injury.py --player P02 --all --report -q
```

**论文公式实现**:

| 公式 | 描述 | 实现位置 |
|------|------|----------|
| Eq. pps_inj | PPS 调整 | `src/scenarios/adjustments.py` |
| Eq. pot_inj | 潜力调整 | `src/scenarios/adjustments.py` |
| Eq. ts_inj | 团队实力调整 | `src/scenarios/adjustments.py` |
| Eq. ticket_rule | 门票收入调整 | `src/scenarios/adjustments.py` |
| Eq. star_rule | 星光收入规则 | `src/scenarios/adjustments.py` |
| Table (T5.tex) | 伤病场景参数 | `src/scenarios/injury.py` |

**输出文件**:
- `outputs/reports/injury_analysis_P01_*.json` - 分析结果 JSON
- `outputs/reports/injury_analysis_P01_*.md` - Markdown 报告
- `outputs/plots/question_5/injury_*.png` - 可视化图表

**伤病场景定义**:

| 场景 | δ | φ_PPS | φ_Pot | 恢复期 |
|------|-----|-------|-------|--------|
| 轻伤 | 0.2 | 0.9 | 1.0 | 1个月 |
| 中伤 | 0.5 | 0.6 | 0.8 | 3个月 |
| 重伤 | 0.8 | 0.2 | 0.3 | 6个月 |

---

## 真实场景数据格式

使用真实数据运行模型时，需要准备以下 CSV 文件。示例文件位于 `data/demo/` 目录。

### 1. 球员阵容 (roster.csv) - **必需**

| 列名 | 类型 | 说明 | 示例 |
|------|------|------|------|
| `player_id` | string | 球员唯一ID | P01 |
| `name` | string | 球员姓名 | Jalen Brunson |
| `position` | string | 位置 (PG/SG/SF/PF/C) | PG |
| `age` | int | 年龄 | 29 |
| `pps` | float | 球员表现评分 (0-100) | 93 |
| `durability` | float | 耐久度评分 (0-100) | 81 |
| `salary_m` | float | 年薪 (百万美元) | 34.94 |
| `minutes_share` | float | 上场时间占比 (0-1) | 0.079 |

**说明**: PPS (Player Performance Score) 是综合评分，计算公式见论文 Eq.13。

### 2. 宏观经济预测 (macro.csv) - **可选**

| 列名 | 类型 | 说明 | 示例 |
|------|------|------|------|
| `month` | int | 月份索引 (1-12) | 1 |
| `disp_income` | float | 纽约人均可支配收入 ($/年) | 72000 |
| `unemployment` | float | 失业率 (0-1) | 0.04 |
| `alt_sports_attn` | float | 替代运动关注度 (0-1) | 0.12 |
| `tv_revenue_m` | float | 月电视收入 (百万美元) | 8.5 |

### 3. 薪资帽预测 (salary_cap.csv) - **可选**

| 列名 | 类型 | 说明 | 示例 |
|------|------|------|------|
| `season` | string | 赛季 | 2025-26 |
| `salary_cap_m` | float | 薪资帽 (百万美元) | 140.6 |
| `luxury_tax_m` | float | 奢侈税线 (百万美元) | 170.8 |
| `apron_1_m` | float | 第一档围裙 (百万美元) | 178.1 |
| `apron_2_m` | float | 第二档围裙 (百万美元) | 188.9 |
| `min_salary_m` | float | 最低薪资 (百万美元) | 1.16 |
| `mle_m` | float | 中产特例 (百万美元) | 12.86 |

### 4. 教练配置 (coach.csv) - **可选**

| 列名 | 类型 | 说明 | 示例 |
|------|------|------|------|
| `coach_id` | string | 教练ID | C01 |
| `name` | string | 教练姓名 | Tom Thibodeau |
| `score` | float | 教练评分 (0-2) | 1.25 |
| `specialty` | string | 专长 (offense/defense/development) | defense |
| `years_experience` | int | 执教年数 | 12 |
| `win_rate_career` | float | 职业生涯胜率 | 0.58 |

### 5. 场馆配置 (venue.csv) - **可选**

| 列名 | 类型 | 说明 | 示例 |
|------|------|------|------|
| `venue_name` | string | 场馆名称 | Madison Square Garden |
| `capacity` | int | 座位容量 | 19812 |
| `base_ticket_price` | float | 基础票价 ($) | 150 |
| `premium_seats` | int | 豪华座位数 | 4500 |
| `ad_slots` | int | 广告位数量 | 45 |
| `food_revenue_per_game_m` | float | 每场餐饮收入 (百万美元) | 0.8 |
| `maintenance_cost_m` | float | 年维护成本 (百万美元) | 2.5 |

### 6. 财务参数 (finance.csv) - **可选**

| 列名 | 类型 | 说明 | 示例 |
|------|------|------|------|
| `category` | string | 类别 (revenue/cost/finance) | revenue |
| `item` | string | 项目名称 | gate_base |
| `base_value` | float | 基础值 | 80.0 |
| `unit` | string | 单位 | M$/year |
| `notes` | string | 备注 | 基础门票收入 |

### 数据来源建议

| 数据类型 | 推荐来源 |
|----------|----------|
| 球员数据 | [Basketball-Reference](https://www.basketball-reference.com), [ESPN](https://www.espn.com/nba/) |
| 合同薪资 | [Spotrac](https://www.spotrac.com/nba/), [HoopsHype](https://hoopshype.com/salaries/) |
| 薪资帽 | [NBA CBA](https://www.nba.com/cba), [RealGM](https://basketball.realgm.com/) |
| 宏观经济 | [BLS](https://www.bls.gov/), [FRED](https://fred.stlouisfed.org/) |

---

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

### 主优化引擎

```bash
conda activate mcm

# 快速模式（推荐首次运行）
python run_engine.py --fast

# 标准运行（12个月）
python run_engine.py --months 12

# 自定义场景数量
python run_engine.py --scenarios 200

# 查看所有选项
python run_engine.py --help
```

### 球员获取策略

```bash
# Demo 数据快速测试
python run_acquisition.py --demo

# 使用真实数据
python run_acquisition.py --data data/real

# 查看帮助
python run_acquisition.py --help
```

---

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
