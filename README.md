# NYK-ADMS: 纽约尼克斯自适应决策管理系统

基于 Rolling-Horizon Stochastic Mixed-Integer Programming (RH-SMIP) 的 NBA 球队决策优化系统。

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
│   └── main/           # 各小问主运行入口
│       ├── config_factory.py      # 统一配置工厂（核心工具）
│       ├── run_engine.py          # 问题1：基础优化模型 (RH-SMIP)
│       ├── run_acquisition.py     # 问题2：球员获取策略
│       ├── run_expansion.py       # 问题3：NBA扩军影响分析
│       ├── run_media_strategy.py  # 问题4：媒体策略优化
│       └── run_injury.py          # 问题5：球员伤病影响量化
├── environment.yml     # Conda 环境
└── pyproject.toml      # 项目配置
```

## 快速开始

**环境准备：**

```bash
# 激活conda环境
conda activate mcm

# 问题1: 基础优化模型 (RH-SMIP)
python scripts/main/run_engine.py --fast           # 快速模式，用于调参
python scripts/main/run_engine.py --months 12      # 完整年度分析

# 问题2: 球员获取策略 
python scripts/main/run_acquisition.py --demo      # 使用demo数据

# 问题3: NBA扩军影响分析
python scripts/main/run_expansion.py --scenarios light

# 问题4: 媒体策略优化
python scripts/main/run_media_strategy.py --demo   

# 问题5: 球员伤病影响量化
python scripts/main/run_injury.py --player P01 --all --report
```

**命令行参数：**

| 参数            | 简写   | 说明                               | 默认值 |
| --------------- | ------ | ---------------------------------- | ------ |
| `--months`    | `-m` | 运行月数                           | 12     |
| `--scenarios` | `-s` | 场景数量                           | 100    |
| `--fast`      | -      | 快速模式（3个w值，10场景，<1分钟） | -      |

## 参数配置与调试

### 参数管理体系

本项目采用**统一参数配置**体系：

- **主配置文件**: `data/params.csv` (5列: category,name,value,type,description)
- **统一配置类**: `scripts/main/config_factory.UnifiedConfig` (单一数据源)
- **参数转换器**: `config_factory.create_input_parameters()` (转换为内部格式)

### 完整参数列表

#### 1. 时间与规划周期参数

| 参数        | 默认值 | 说明                |
| ----------- | ------ | ------------------- |
| `H`       | 120    | 规划期限 (月)       |
| `delta_t` | 1      | 时间步长 (月)       |
| `T0`      | 24     | 竞争力约束窗口 (月) |
| `gamma`   | 0.99   | 月度折现因子        |

#### 2. CVaR风险参数

| 参数      | 默认值 | 说明           |
| --------- | ------ | -------------- |
| `alpha` | 0.95   | CVaR置信水平   |
| `eta`   | 0.25   | CVaR风险预算   |
| `tau`   | 0.5    | 伤病严重性阈值 |

#### 3. 竞争力约束参数

| 参数      | 默认值 | 说明           |
| --------- | ------ | -------------- |
| `S_min` | 0.48   | 最低竞争力阈值 |

#### 4. 胜场映射参数

| 参数   | 默认值 | 说明         |
| ------ | ------ | ------------ |
| `a0` | -55.0  | 胜场映射截距 |
| `a1` | 0.25   | 胜场映射斜率 |

#### 5. 市场饱和度参数

| 参数   | 默认值 | 说明           |
| ------ | ------ | -------------- |
| `K`  | 1.0    | 饱和度最大值   |
| `r`  | 0.15   | 饱和度曲线斜率 |
| `W0` | 41.0   | 饱和度曲线中心 |

#### 6. 化学反应参数

| 参数        | 默认值 | 说明           |
| ----------- | ------ | -------------- |
| `gamma_1` | 0.02   | 连胜效应系数   |
| `gamma_2` | 0.05   | 稳定期效应系数 |

#### 7. 教练/员工效应参数

| 参数            | 默认值 | 说明         |
| --------------- | ------ | ------------ |
| `coach_score` | 1.0    | 教练评分     |
| `alpha_s`     | 0.1    | 员工投入系数 |

#### 8. 伤病DRO参数

| 参数      | 默认值 | 说明         |
| --------- | ------ | ------------ |
| `kappa` | 0.1    | 伤病损失指数 |

#### 9. 财务约束参数

| 参数         | 默认值 | 说明                    |
| ------------ | ------ | ----------------------- |
| `C_min`    | 10.0   | 最低流动性 (百万美元)   |
| `D_max`    | 500.0  | 最大债务限额 (百万美元) |
| `psi_DSCR` | 1.2    | 最低偿债覆盖率          |
| `r_debt`   | 0.05   | 年化债务利率            |

#### 10. 薪资帽参数

| 参数                 | 默认值  | 说明                       | 使用情况    |
| -------------------- | ------- | -------------------------- | ----------- |
| `cap_2026`         | 140.588 | 2025-26薪资帽 (百万美元)   | ✅ 活跃使用 |
| `luxury_threshold` | 170.814 | 2025-26奢侈税线 (百万美元) | ✅ 活跃使用 |
| `apron_level`      | 250.0   | 围裙线 (硬上限)            | ✅ 活跃使用 |

#### 11. 收入模型参数

| 参数                   | 默认值  | 说明                         |
| ---------------------- | ------- | ---------------------------- |
| `baseline_di`        | 70000.0 | 基准可支配收入 (美元/年)     |
| `delta_alt`          | 0.1     | 替代运动竞争强度             |
| `beta_star`          | 5.0     | 明星收入系数 (百万美元)      |
| `B_ref`              | 100.0   | 参考品牌分                   |
| `base_gate_revenue`  | 80.0    | 基础门票收入 (百万美元/年)   |
| `base_merch_revenue` | 30.0    | 基础周边收入 (百万美元/年)   |
| `base_sponsor_per`   | 3.0     | 每个赞助商收入 (百万美元/年) |

#### 12. 成本模型参数

| 参数              | 默认值 | 说明                       |
| ----------------- | ------ | -------------------------- |
| `C_fixed`       | 50.0   | 固定运营成本 (百万美元/年) |
| `tax_rate_1`    | 1.5    | 第一档税率                 |
| `tax_rate_2`    | 1.75   | 第二档税率                 |
| `tax_rate_3`    | 2.5    | 第三档税率                 |
| `tax_bracket_1` | 5.0    | 第一档区间 (百万美元)      |
| `tax_bracket_2` | 10.0   | 第二档区间                 |

#### 13. 终值DCF参数

| 参数         | 默认值 | 说明             |
| ------------ | ------ | ---------------- |
| `r_WACC`   | 0.08   | 加权平均资本成本 |
| `g_growth` | 0.03   | 终值增长率       |

#### 14. 阵容约束

| 参数           | 默认值 | 说明         |
| -------------- | ------ | ------------ |
| `roster_min` | 13     | 最少阵容人数 |
| `roster_max` | 18     | 最多阵容人数 |

#### 15. 初始状态参数

| 参数                         | 默认值 | 说明                    |
| ---------------------------- | ------ | ----------------------- |
| `initial_cash`             | 50.0   | 初始现金 (百万美元)     |
| `initial_debt`             | 0.0    | 初始债务 (百万美元)     |
| `initial_days_stable`      | 90     | 初始稳定期 (天)         |
| `initial_streak`           | 3      | 初始连胜/连败           |
| `initial_win_rate`         | 0.6    | 初始近期胜率            |
| `initial_fan_satisfaction` | 0.7    | 初始球迷满意度          |
| `initial_brand_value`      | 3000.0 | 初始品牌价值 (百万美元) |

#### 16. 场景生成与求解器配置

| 参数                      | 默认值  | 说明               |
| ------------------------- | ------- | ------------------ |
| `n_scenarios`           | 100     | 场景数量           |
| `random_seed`           | 42      | 随机种子           |
| `solver_backend`        | "HIGHS" | 求解器后端         |
| `solver_timeout`        | 3600    | 求解器超时 (秒)    |
| `mip_gap`               | 0.01    | MIP相对间隙        |
| `solver_use_gpu`        | False   | 是否启用GPU加速    |
| `solver_gpu_id`         | 0       | GPU设备ID          |
| `bundle_max_iter`       | 100     | Bundle最大迭代     |
| `bundle_tol`            | 1e-4    | Bundle收敛容差     |
| `bundle_mu`             | 1.0     | 近端参数           |
| `bundle_size`           | 20      | 最大Bundle大小     |
| `lagrangian_max_iter`   | 50      | Lagrangian最大迭代 |
| `lagrangian_step_init`  | 1.0     | Lagrangian初始步长 |
| `lagrangian_step_decay` | 0.95    | Lagrangian步长衰减 |
| `w_grid_min`            | 0.0     | w网格下界          |
| `w_grid_max`            | 1.0     | w网格上界          |
| `w_grid_step`           | 0.1     | w网格步长          |
| `rho_mu`                | 0.1     | DRO均值偏差半径    |
| `rho_sigma`             | 0.2     | DRO标准差偏差半径  |

#### 17. PPS权重

| 参数    | 默认值 | 说明       |
| ------- | ------ | ---------- |
| `w_O` | 0.25   | 进攻权重   |
| `w_I` | 0.15   | 影响力权重 |
| `w_P` | 0.15   | 潜力权重   |
| `w_D` | 0.15   | 防守权重   |
| `w_R` | 0.10   | 篮板权重   |
| `w_A` | 0.10   | 助攻权重   |
| `w_B` | 0.10   | 品牌权重   |

#### 18. 扩军参数

| 参数                  | 默认值 | 说明         | 使用情况                |
| --------------------- | ------ | ------------ | ----------------------- |
| `expansion_enabled` | False  | 是否启用扩军 | ⚠️ 仅在扩军脚本中使用 |

#### 19. 媒体策略参数

| 参数                     | 默认值 | 说明                      | 使用情况                |
| ------------------------ | ------ | ------------------------- | ----------------------- |
| `media_enabled`        | False  | 是否启用媒体策略          | ⚠️ 仅在媒体脚本中使用 |
| `base_streaming_rev`   | 15.0   | 基础流媒体收入 (百万美元) | ⚠️ 仅在媒体脚本中使用 |
| `streaming_elasticity` | 0.5    | 流媒体投资弹性            | ⚠️ 仅在媒体脚本中使用 |

**论文假设说明：**

根据代码分析，能确认以下论文假设：

1. **薪资帽固定**: 薪资帽在整个仿真过程中保持 $140.588M 不变，不使用增长参数
2. **扩军与媒体参数**: 仅在相应的问题脚本中启用，核心模型默认关闭

### 真实场景数据格式

使用真实数据运行模型时，需要准备以下 CSV 文件。示例文件位于 `data/demo/` 目录。

#### 1. 球员阵容 (roster.csv) - **必需**

| 列名              | 类型   | 说明                 | 示例          |
| ----------------- | ------ | -------------------- | ------------- |
| `player_id`     | string | 球员唯一ID           | P01           |
| `name`          | string | 球员姓名             | Jalen Brunson |
| `position`      | string | 位置 (PG/SG/SF/PF/C) | PG            |
| `age`           | int    | 年龄                 | 29            |
| `pps`           | float  | 球员表现评分 (0-100) | 93            |
| `durability`    | float  | 耐久度评分 (0-100)   | 81            |
| `salary_m`      | float  | 年薪 (百万美元)      | 34.94         |
| `minutes_share` | float  | 上场时间占比 (0-1)   | 0.079         |

**说明**: PPS (Player Performance Score) 是综合评分，计算公式见论文 Eq.13。

#### 2. 宏观经济预测 (macro.csv) - **可选**

| 列名                | 类型  | 说明                      | 示例  |
| ------------------- | ----- | ------------------------- | ----- |
| `month`           | int   | 月份索引 (1-12)           | 1     |
| `disp_income`     | float | 纽约人均可支配收入 ($/年) | 72000 |
| `unemployment`    | float | 失业率 (0-1)              | 0.04  |
| `alt_sports_attn` | float | 替代运动关注度 (0-1)      | 0.12  |
| `tv_revenue_m`    | float | 月电视收入 (百万美元)     | 8.5   |

#### 3. 薪资帽预测 (salary_cap.csv) - **可选**

| 列名             | 类型   | 说明                  | 示例    |
| ---------------- | ------ | --------------------- | ------- |
| `season`       | string | 赛季                  | 2025-26 |
| `salary_cap_m` | float  | 薪资帽 (百万美元)     | 140.6   |
| `luxury_tax_m` | float  | 奢侈税线 (百万美元)   | 170.8   |
| `apron_1_m`    | float  | 第一档围裙 (百万美元) | 178.1   |
| `apron_2_m`    | float  | 第二档围裙 (百万美元) | 188.9   |
| `min_salary_m` | float  | 最低薪资 (百万美元)   | 1.16    |
| `mle_m`        | float  | 中产特例 (百万美元)   | 12.86   |

#### 4. 教练配置 (coach.csv) - **可选**

| 列名                 | 类型   | 说明                               | 示例          |
| -------------------- | ------ | ---------------------------------- | ------------- |
| `coach_id`         | string | 教练ID                             | C01           |
| `name`             | string | 教练姓名                           | Tom Thibodeau |
| `score`            | float  | 教练评分 (0-2)                     | 1.25          |
| `specialty`        | string | 专长 (offense/defense/development) | defense       |
| `years_experience` | int    | 执教年数                           | 12            |
| `win_rate_career`  | float  | 职业生涯胜率                       | 0.58          |

#### 5. 场馆配置 (venue.csv) - **可选**

| 列名                        | 类型   | 说明                    | 示例                  |
| --------------------------- | ------ | ----------------------- | --------------------- |
| `venue_name`              | string | 场馆名称                | Madison Square Garden |
| `capacity`                | int    | 座位容量                | 19812                 |
| `base_ticket_price`       | float  | 基础票价 ($)            | 150                   |
| `premium_seats`           | int    | 豪华座位数              | 4500                  |
| `ad_slots`                | int    | 广告位数量              | 45                    |
| `food_revenue_per_game_m` | float  | 每场餐饮收入 (百万美元) | 0.8                   |
| `maintenance_cost_m`      | float  | 年维护成本 (百万美元)   | 2.5                   |

#### 6. 财务参数 (finance.csv) - **可选**

| 列名           | 类型   | 说明                        | 示例         |
| -------------- | ------ | --------------------------- | ------------ |
| `category`   | string | 类别 (revenue/cost/finance) | revenue      |
| `item`       | string | 项目名称                    | gate_base    |
| `base_value` | float  | 基础值                      | 80.0         |
| `unit`       | string | 单位                        | M$/year      |
| `notes`      | string | 备注                        | 基础门票收入 |

#### 数据来源建议

| 数据类型 | 推荐来源                                                                                  |
| -------- | ----------------------------------------------------------------------------------------- |
| 球员数据 | [Basketball-Reference](https://www.basketball-reference.com), [ESPN](https://www.espn.com/nba/) |
| 合同薪资 | [Spotrac](https://www.spotrac.com/nba/), [HoopsHype](https://hoopshype.com/salaries/)           |
| 薪资帽   | [NBA CBA](https://www.nba.com/cba), [RealGM](https://basketball.realgm.com/)                    |
| 宏观经济 | [BLS](https://www.bls.gov/), [FRED](https://fred.stlouisfed.org/)                               |

**Mock 数据说明**: demo 数据位于 `data/demo/`，字段格式已对齐真实数据要求（T027-T028）。详见 [data/demo/README.md](data/demo/README.md)。

## 关键参数

| 参数   | 值   | 描述            |
| ------ | ---- | --------------- |
| H      | 120  | 计划周期 (月)   |
| Δt    | 1    | 决策间隔 (月)   |
| α     | 0.95 | CVaR 置信水平   |
| η     | 0.25 | 模糊集半径      |
| T₀    | 24   | 锦标赛窗口 (月) |
| S^min  | 0.48 | 最低竞争力      |
| \|Ω\| | 100  | 默认场景数      |

## Q1

**代码流程**

```
engine.solve(state, w=None)  # w=None 触发 w* 网格搜索，否则用固定的w求解
   ↓
grid_search_w()  # 在 w ∈ [0, 1] 上枚举（每个w值独立优化）
   ↓
for each w: ProximalBundleMethod.solve(state, scenarios, w)
   ↓
   _solve_lagrangian_subproblem()  # 处理CVaR预算、流动性、竞争力等复杂约束
      ↓
   _solve_qp_subproblem()  # 使用CVXPY+HiGHS求解二次规划
   ↓
   compute_objective(w)  # 目标值: J(x) = w·E[Profit] + (1-w)·CVaR
   ↓
   feasibility_pump()  # 修复整数变量(n_spon, n_ads, n_st等)
   ↓
返回 (w_star, SolverResult) 其中SolverResult满足所有约束且目标值最大
```

**命令行参数**

```bash
python scripts/main/run_engine.py --months 12      # 12个月优化
python scripts/main/run_engine.py --fast           # 快速模式(<1分钟)
python scripts/main/run_engine.py --step 0.2       # 自定义w网格步长
python scripts/main/run_engine.py --scenarios 50   # 自定义场景数
python scripts/main/run_engine.py --no-compact     # 详细日志模式
```

## Q2

**原题要求：** 根据球队需求开发球员获取策略（草案、自由球员、交易等）

**本质调整：** 通过调整风险偏好参数(gamma_2, beta_star)，在同一RH-SMIP框架下重点关注引援决策变量(y_star, r_rookie, n_st, y_ext)的最优选择

**代码流程**

```
run_acquisition_optimization() 
   ↓
create_full_setup()  # 创建: engine(Proximal Bundle), initial_state, scenarios
   ↓
调整参数: gamma_2=0.08(凸显稳定期价值), beta_star=6.0(明星效应)
   ↓
for month in range(n_months):
   ↓
   engine.solve(current_state, w=None)  # 网格搜索w*, 获取最优决策
      ↓
   decision: y_star(明星引援?), r_rookie(新秀比例), n_st(交易数), y_ext(续约年数)
      ↓
   current_state = engine.step()  # 状态转移
   ↓
输出: 月度决策与w*序列
```

**数据输出** ([run_acquisition.py](scripts/main/run_acquisition.py) 第85-93行):
```
月份  | y_star | r_rookie | n_st | y_ext | 期望利润
-----|--------|---------|------|-------|--------
 1   |  否    |  30%    |  1   |  0    | $12.50M
 2   |  是    |  25%    |  0   |  2    | $14.23M
```
**输出位置：** `outputs/logs/acquisition_*.log` (逐月记录)

**命令行参数**

```bash
python scripts/main/run_acquisition.py --months 12         # 12个月
python scripts/main/run_acquisition.py --fast              # 快速模式
python scripts/main/run_acquisition.py --verbose           # 详细日志
python scripts/main/run_acquisition.py --no-compact        # 关闭紧凑模式
```

## Q3

**原题要求：** 分析NBA扩军（新增球队）对球队策略的影响，比较不同扩军地点的差异

**本质调整：** 对比基线(无扩军)与三个扩军场景(BOS/NYC/MIN)的决策，量化Δx* 策略变化

**代码流程**

```
run_expansion_optimization(config, n_months)
   ↓
run_baseline()  # 创建baseline: engine, 无扩军参数
   ↓
for scenario in ['BOS', 'NYC', 'MIN']:
   ↓
   run_single_scenario(scenario)  # 创建: engine(扩军参数注入), 32队参数
      ↓
      engine.solve()  # 重新求解，获取x*(32队)
      ↓
   compute_strategy_delta(baseline, scenario)  # Δx* = x*(扩军) - x*(基线)
   ↓
generate_comparison_report()  # 输出对比表格
```

**数据输出** ([run_expansion.py](scripts/main/run_expansion.py) 第304-325行):
```
| 场景 | 竞争密度 | 差旅增量 | 累计利润 | Δ利润 |
|------|---------|---------|---------|--------|
| BASELINE | 1.000 | 0 km | $150.5M | - |
| BOS | 1.013 | 8400 km | $147.2M | -$3.3M |
| NYC | 1.067 | 15200 km | $141.8M | -$8.7M |
| MIN | 1.034 | 10500 km | $145.6M | -$4.9M |

策略变化Δx* (示例行):
| 策略维度 | BOS | NYC | MIN |
|--------|-----|-----|-----|
| 票价乘数 | +0.065 | +0.142 | +0.008 |
| 赞助商数 | +1 | +3 | +2 |
```

**输出位置：** `outputs/reports/expansion_comparison_report.md`

**命令行参数**

```bash
python scripts/main/run_expansion.py --months 12          # 12个月
python scripts/main/run_expansion.py --fast               # 快速模式
python scripts/main/run_expansion.py --scenario BOS       # 仅运行BOS场景
python scripts/main/run_expansion.py --no-expansion       # 仅运行基线
python scripts/main/run_expansion.py --verbose            # 详细输出
```

## Q4

**原题要求：** 开发媒体策略优化方案，包括流媒体投资、赞助商管理等

**本质调整：** 在RH-SMIP框架下，通过调整媒体相关参数(base_streaming_rev, streaming_elasticity)，优化媒体决策变量(r_stream, n_spon)的选择

**代码流程**

```
run_media_optimization(config, n_months)
   ↓
create_full_setup()  # 创建: engine(Proximal Bundle), initial_state, scenarios
   ↓
调整参数: media_enabled=True, base_streaming_rev=15.0, streaming_elasticity=0.5
   ↓
for t in range(n_months):
   ↓
   engine.solve(state, w=None)  # 网格搜索w*, 获取最优决策
      ↓
   提取媒体决策 (r_stream, n_spon)
      ↓
   compute_media_revenue() / compute_media_cost()
      ↓
   engine.step()  # 状态转移
   ↓
analyze_w_vs_media()  # w* 与媒体投资关系
   ↓
plot_media_analysis() + generate_report()
```

**数据输出** ([run_media_strategy.py](scripts/main/run_media_strategy.py) 第XX-XX行):
```
月份  | r_stream | n_spon | 媒体收入 | 媒体成本 | 净收益
-----|----------|--------|---------|---------|--------
 1   |  0.2     |  5     | $5.0M   | $2.0M   | $3.0M
 2   |  0.3     |  6     | $6.5M   | $2.5M   | $4.0M
```
**输出位置：** `outputs/reports/media_strategy_summary.md`

**命令行参数**

```bash
python scripts/main/run_media_strategy.py --months 12         # 12个月
python scripts/main/run_media_strategy.py --fast              # 快速模式
python scripts/main/run_media_strategy.py --verbose           # 详细日志
python scripts/main/run_media_strategy.py --demo              # 使用demo数据
```

## Q5

**原题要求：** 量化球员伤病对球队策略的影响

**本质调整：** 通过对比基线与伤病场景的决策变化，量化伤病对利润、胜场和风险的影响

**代码流程**

```
solve_with_injury(engine, base_state, player_id, severity)
   ↓
[Step 1] engine.solve(baseline_state)  # 求解基线 x*(S_t)
   ↓
[Step 2] apply_injury_to_state()  # 创建伤病状态 S_t^inj
   ↓
[Step 3] engine.solve(injured_state)  # 求解伤病 x*(S_t^inj)
   ↓
[Step 4] Δx* = x*(injured) - x*(baseline)  # 决策变化
   ↓
analyze_all_scenarios_with_optimizer()  # 遍历 light/moderate/severe
   ↓
返回 {delta_decision, impact: {wins_lost, profit_change, cvar_change}}
```

**数据输出** ([run_injury.py](scripts/main/run_injury.py) 第XX-XX行):
```
伤病严重程度 | 胜场损失 | 利润变化 | CVaR变化
------------|---------|---------|---------
轻微       | -2      | -$5.0M  | +0.05
中度       | -5      | -$12.0M | +0.12
严重       | -10     | -$25.0M | +0.25
```
**输出位置：** `outputs/reports/injury_analysis_P01_20260202_XXXXXX.md`

**命令行参数**

```bash
python scripts/main/run_injury.py --player P01 --all --report    # 分析P01所有严重程度
python scripts/main/run_injury.py --player P01 --severity moderate  # 仅中度伤病
python scripts/main/run_injury.py --fast                          # 快速模式
python scripts/main/run_injury.py --verbose                       # 详细输出
```


## 许可证

MIT License

## 引用

如使用本项目，请引用原论文。
