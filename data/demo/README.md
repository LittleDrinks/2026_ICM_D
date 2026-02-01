# Demo 数据说明

本目录包含 NYK-ADMS 决策引擎的演示数据集（已更新为真实数据格式，T027-T028）。

## 文件说明

### roster.csv - 球员阵容

| 字段 | 类型 | 说明 |
|------|------|------|
| player_id | string | 球员唯一标识 |
| name | string | 球员姓名 |
| position | enum | 位置 (PG/SG/SF/PF/C) |
| pps | float | Player Performance Score [0-100] |
| O | float | 进攻评分 Offense [0-100] |
| I | float | 内线能力 Inside [0-100] |
| P | float | 外线/组织 Perimeter/Playmaking [0-100] |
| D | float | 防守评分 Defense [0-100] |
| R | float | 篮板评分 Rebounding [0-100] |
| A | float | 助攻/运动能力 Assist/Athleticism [0-100] |
| B | float | 品牌价值 Brand [0-100] |
| potential | float | 潜力值 [0-100] |
| durability | float | 耐久性 [0-100] |
| salary | float | 年薪 (百万美元) |
| remaining_years | int | 合同剩余年限 |
| expected_minutes | float | 预期上场时间 (分钟/场) |

### finance.csv - 月度财务数据

按月（1-12）提供的财务数据时间序列：

| 字段 | 类型 | 说明 |
|------|------|------|
| month | int | 月份 (1-12) |
| tv_revenue | float | 月度电视转播收入 (M$) |
| gate_revenue | float | 月度门票收入 (M$) |
| merch_revenue | float | 月度商品/赞助收入 (M$) |
| op_cost_fixed | float | 月度固定运营成本 (M$) |
| luxury_tax_threshold | float | 奢侈税线 (M$) |
| salary_cap | float | 工资帽 (M$) |

### macro.csv - 宏观经济数据

按月（1-12）提供的宏观经济指标：

| 字段 | 类型 | 说明 |
|------|------|------|
| month | int | 月份 (1-12) |
| disp_income_ny | float | 纽约地区可支配收入 ($/年) |
| unemployment | float | 失业率 [0-1] |
| alt_sports_attn | float | 替代体育关注度 [0-1] |

### coach.csv - 教练与胜率数据

按月（1-12）提供的教练指标时间序列：

| 字段 | 类型 | 说明 |
|------|------|------|
| month | int | 月份 (1-12) |
| coach_score | float | 教练评分 [0-2]，1.0 为联盟平均 |
| win_rate_recent | float | 近期胜率 [0-1] |

### venue.csv - 场馆数据

按月（1-12）提供的场馆指标时间序列：

| 字段 | 类型 | 说明 |
|------|------|------|
| month | int | 月份 (1-12) |
| maintenance_budget | float | 月度场馆维护预算 (M$) |
| ads_count | int | 广告位数量 |

### salary_cap.csv - 工资帽预测

10 年工资帽预测数据（保持原格式）：

| 字段 | 说明 |
|------|------|
| season | 赛季 (如 2025-26) |
| salary_cap_m | 工资帽 (M$) |
| luxury_tax_m | 奢侈税线 (M$) |
| apron_1_m | 第一围裙线 (M$) |
| apron_2_m | 第二围裙线 (M$) |
| min_salary_m | 底薪 (M$) |
| mle_m | 中产特例 (M$) |

## 论文公式对应

- **Eq.13 (PPS)**: `pps = w_O*O + w_I*I + w_P*P + w_D*D + w_R*R + w_A*A + w_B*B`
- **Eq.14 (Potential)**: 使用 `potential`, `durability`
- **Eq.15 (TS_raw)**: `TS_raw = Σ (expected_minutes/48) * pps`
- **Eq.20 (M_macro)**: 使用 `disp_income_ny`, `unemployment`, `alt_sports_attn`
- **Eq.25 (Revenue)**: 使用 `tv_revenue`, `gate_revenue`, `merch_revenue`
- **Eq.26 (Cost)**: 使用 `salary`, `op_cost_fixed`
- **Eq.29 (DCF)**: 终值计算（参数在 src/core/params.py）

## 使用方法

```python
from src.engine.inputs import load_acquisition_inputs

# 加载 demo 数据
inputs = load_acquisition_inputs("data/demo")
print(f"阵容球员数: {len(inputs.roster)}")
print(f"w* 权重: {inputs.w_star}")
```

## 真实数据替换指南

将真实数据按上述字段格式准备为 CSV 文件，放置在 `data/real/` 目录下，然后运行：

```bash
python run_acquisition.py --data data/real
```

**注意事项**：
- 所有月度数据应对齐到同一时间范围（如 1-12 月对应单赛季）
- 缺失字段会导致加载失败并报错
- 数值范围应符合约束（如 PPS/潜力在 0-100）
