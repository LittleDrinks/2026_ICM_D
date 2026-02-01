<!--
## SYNC IMPACT REPORT

**Version Change**: 1.4.0 → 1.5.0 (MINOR release - pre-implementation reading mandate)

**Modified Sections**:
- Principle II (AMENDED): Added pre-implementation reading checklist as gate

**Added Sections**:
- "实现前阅读清单（Pre-Implementation Reading Mandate）" (new subsection under "治理")

**Key Amendment Triggers for Future Updates**:
- Changes to paper (T1_8.tex) require Principle I updates
- New input categories beyond Table 1 require Principle III + IV amendments
- Solver algorithm changes require Solver Compliance section update

-->

# NYK-ADMS Decision Engine Constitution

<!-- The New York Knicks Automated Dynamic Management System -->

## Core Principles

### I. 论文完美复刻（1:1 保真度）

论文（T1_8.tex）中的每个模型组件、方程式和约束条件都**必须**不做简化地实现。所有数学符号、参数定义和算法步骤都是强制性的。**代码注释中的数学记号必须严格遵循论文原文的 LaTeX notation，避免自创缩写或口语化表述，防止引起歧义**。

**公式实现原则**：
- **正常情况下禁止改变公式**：实现时必须按论文原文编码，不可简化、近似或改写
- **论文问题处理**：论文尚处于验证阶段，可能存在参数归一化不明确、符号歧义或逻辑不一致等问题
- **立即停止与报告流程**：发现论文中的不合理之处，立刻停止当前实现任务，生成问题报告（见"论文验证与问题报告流程"）

#### 注释规范（见下文"数学注释与 LaTeX Notation 规约"）
- 每个函数必须标注对应的论文方程编号
- 变量命名和符号使用必须与论文一致
- 禁止使用非正式的变量别名（如用 `team_str` 代替 `TS_adj`）

### 论文验证与问题报告流程

当发现论文本身存在问题（而非实现问题），应遵循以下流程：

#### 问题类型（示例）
1. **参数不明确**：某参数是否应归一化？值域范围是什么？
2. **符号歧义**：同一符号在不同位置有不同含义（如 `I_{i,t}` 既是属性又是损失系数）
3. **逻辑矛盾**：约束条件相互冲突或与目标函数不一致
4. **数值问题**：参数推荐值不合理（如概率 > 1）
5. **缺失信息**：关键参数、函数定义或边界条件在论文中未给出

#### 立即停止检查清单
遇到以下情况，**立刻停止实现**，准备问题报告：
- [ ] 发现参数取值范围不合理或自相矛盾
- [ ] 符号定义含混，不清楚是哪个符号的实例
- [ ] 方程左右两边量纲不匹配（如时间序列与标量混合）
- [ ] 递归定义存在基础情况缺失（如差分方程的初值条件不给）
- [ ] 论文图表与文字描述不符

#### 问题报告格式

**报告位置**：`docs/paper-issues/issue-{YYMMDD-HHMM}-{SHORT_TITLE}.md`

**报告模板**：
```markdown
# 论文问题 #{ID}: [简短标题]

**发现日期**: 2026-02-01  
**发现者**: [你的名字]  
**状态**: 待验证

## 问题描述

[清楚地描述问题是什么，引用论文位置如 "T1_8.tex Section 3, Eq. 16"]

### 具体表现

- **发现点**：在实现 `compute_xxx()` 时
- **预期**：论文说 "XXX 归一化到 [0, 1]"
- **实际**：方程 YYY 没有给出归一化方法，输入数据可能超出范围

### 论文引用

- T1_8.tex Section 3, Eq. 13-19
- Appendix A, Table 1, row "符号名"

## 建议与依赖

- **阻塞任务**：`src/models/performance.py::compute_pps()`
- **影响范围**：所有依赖 PPS 的下游计算
- **可能解决方案**（不改变公式，仅为参考）：
  - 选项 A：使用论文推荐的默认值（如果有）
  - 选项 B：从历史数据估计参数
  - 选项 C：向论文作者或指导员咨询

## 处理决策

[ ] 由指导员或论文团队解释  
[ ] 等待论文更新版本  
[ ] 标记为"实现中已假设 XXX"（在代码注释中明确）

---
```

#### 报告后的处理

报告提交后，开发进程**不应继续依赖该模块**：
- 将相关任务标记为"阻塞" (blocked)
- 转向不依赖该模块的其他任务
- 一旦问题得到澄清（论文修正或指导确认），更新问题报告状态为"已解决"，取消阻塞

#### 示例报告

一旦问题报告生成，应当**立刻中止实现**，不要猜测或引入启发式方案：

❌ **错误做法**：
```python
# 论文 Eq. 13 没有明确说明 w_O 的取值，但我们假设它默认为 0.2
w_O = 0.2  # 假设值
```

✅ **正确做法**：
```python
# BLOCKED: 见 docs/paper-issues/issue-2026021-pps-weight.md
# 论文 Eq. 13 没有给出权重系数 w_O, w_I, ... 的具体值或归一化方法
# 无法继续实现，等待论文澄清
raise NotImplementedError(
    "compute_performance_score() 阻塞：权重系数不明确。"
    "参考问题报告: docs/paper-issues/issue-2026021-pps-weight.md"
)
```

### II. 测试驱动再现（强制）

决策引擎强制执行 TDD：

- 单元测试：各组件（PPS、收益、CVaR）的孤立测试
- 集成测试：多周期仿真的端到端测试
- 基线对比：B1（仅胜负）、B2（仅利润）、B3（确定性消融）

当直接测试不可行（例如深度学习）时，**输出必须在三组不同输入场景下可解释**，并附带显式的敏感性分析。

**MVP 接口声明策略**（第一阶段允许）：

- 未实现的模块应声明接口 + 留详细注释说明（见下文"MVP 实现策略"）
- 禁止用弱化启发式代替真实算法（如用平均风险代替 CVaR）
- 所有推迟到后期阶段的功能必须有 TODO 标记、依赖说明和链接到 spec

### III. 完整输入规范（表1 驱动）

T1_8.tex Appendix A（表1）中的所有必需输入**必须**在求解器执行前显式提供。禁止隐含参数或"假设"值。缺失的输入会阻断求解器；引擎报告哪些输入仍未指定。

### IV. 环境与再现栈

开发使用 conda `mcm` 环境（在 environment.yml 中指定）。所有 Python 模块、求解器和依赖项都被固定。代码在不同机器上运行完全一致。月度滚动优化按确定性方式更新状态（论文方程 8–14）。

### V. 可解释输出语义

每个决策变量和诊断输出（CVaR 激活率、λ_CVaR 影子价格、制度转换）都有人类可读的解释，与业务意图挂钩。第一年行动计划（表3）必须既**机器可读**又**业务可执行**，触发条件显式陈述。

## 语言与本地化政策

### 中文优先（Chinese-First）

- **文档**：所有文档、README、设计文档使用中文，英文用于技术术语（保留论文中的变量名和缩写）
- **代码注释**：函数、类、算法描述使用中文；数学注释保留符号（如 PPS, CVaR, DRO）
- **输出格式**：print、日志、错误消息使用中文
- **图表/表格**：表头和轴标签用英文（便于论文对标和学术交流）；图例和说明用中文

### 例外（English Only）

- 变量名、函数名、类名保持英文
- 数学术语符号保留原形（α, η, λ, ∈, etc.）
- 第三方库函数调用和 API 文档参考保持英文

## MVP 实现策略

在最小可行版本开发中，允许**声明接口但暂不实现**，遵循以下规则：

### ✅ 允许的做法

```python
class CVaRBudget:
  """CVaR 约束评估（论文方程 32-33）"""
  
    def evaluate(self, decision_x: dict, scenario_omega: dict) -> float:
        """
        计算 CVaR 预算的剩余额度
      
        未在 MVP 中实现。
      
        TODO (Phase 2): 实现方程 32-33 的完整 CVaR 计算
          涉及: (1) 伤害场景生成, (2) 薪资损失积分, (3) 分布鲁棒优化
          依赖: InjuryModel, ScenarioGenerator（spec 第4章）
          论文参考: T1_8.tex Section 4, Appendix A (Table 1)
        """
        raise NotImplementedError(
            f"CVaR 评估已推迟到 Phase 2。"
            f"当前求解器使用名义风险（无DRO尾部保护）。"
        )
```

### ❌ 禁止的做法

```python
# 错误示例 1：用弱化启发式代替（偏离论文）
def evaluate(self, decision_x: dict, scenario_omega: dict) -> float:
    # 弱化版本：仅用均值风险而非 CVaR
    return sum(player.salary for player in roster) * 0.1  # ❌ 不符合宪法

# 错误示例 2：无文档的静默失败
def evaluate(self, decision_x: dict, scenario_omega: dict) -> float:
    return 0.0  # ❌ 无注释无法追踪，下游结果错误

# 错误示例 3：部分实现混淆意图
def evaluate(self, decision_x: dict, scenario_omega: dict) -> float:
    # 仅处理无伤害情景
    if not scenario_omega.get('injuries'):
        return self._compute_cvar_nominal(decision_x)
    # 伤害情景：返回虚假值
    return 0.99  # ❌ 隐瞒实现缺陷
```

### MVP 阶段检查清单

- [ ] 所有未实现函数都有 `raise NotImplementedError` 带详细消息
- [ ] TODO 标记包含：Phase 编号、涉及的方程式编号、依赖的输入/模块
- [ ] 论文引用明确（"T1_8.tex Section X" 或 "Appendix A Table 1"）
- [ ] 推迟到 Phase 2+ 的模块在 spec 的"范围"部分已明确标记

## 实现标准

### 数学完整性

- Sections 3–6（性能、财务、优化）中的所有方程必须按书面内容编码
- 状态向量 S_t（方程 8）组件完整；禁止简化
- RH-SMIP 求解器（Lagrangian 松弛 + Proximal Bundle）是规范算法；简化求解器不符合要求

### 数学注释与 LaTeX Notation 规约

**强制要求**：所有代码注释中涉及数学记号的部分必须与论文原文的 LaTeX notation 完全一致，避免引起歧义。

#### ✅ 允许的做法

```python
def compute_performance_score(
    O: float,
    I: float,
    P: float,
    D: float,
    R: float,
    A: float,
    B: float,
    w_O: float,
    w_I: float,
    w_P: float,
    w_D: float,
    w_R: float,
    w_A: float,
    w_B: float,
) -> float:
    """
    计算球员表现分 PPS。
    
    方程参考: T1_8.tex Eq. 13
    
    LaTeX notation:
      PPS_{i,t} = w_O O_{i,t} + w_I I_{i,t} + w_P P_{i,t} 
                  + w_D D_{i,t} + w_R R_{i,t} + w_A A_{i,t} + w_B B_{i,t}
    
    符号定义:
      - PPS_{i,t}: 球员 i 在月 t 的表现分
      - O_{i,t}: 进攻属性（offensive attribute）
      - I_{i,t}: 伤害属性（injury attribute，即伤害风险）
      - P_{i,t}: 潜力属性（potential attribute）
      - D_{i,t}: 防守属性（defensive attribute）
      - R_{i,t}: 篮板属性（rebounding attribute）
      - A_{i,t}: 助攻属性（assist attribute）
      - B_{i,t}: 关键球属性（clutch attribute）
      - w_*: 对应属性的权重系数
    
    参数:
      O, I, P, D, R, A, B: 原始属性值
      w_O, w_I, ..., w_B: 论文表1 中指定的权重
      
    返回:
      PPS 值（无量纲）
      
    未在 MVP 中实现（方程 3 的完整参数表仍在收集）。
    TODO (Phase 1b): 从论文 Table 1 加载权重系数 w_O, w_I, ..., w_B
    """
    raise NotImplementedError(
        "compute_performance_score() 推迟到 Phase 1b。"
        "需要论文 Table 1 的权重参数。"
    )
```

```python
def compute_team_strength_adjusted(
    ts_raw: float,
    c_chem: float,
    i_inj_dro: float,
    e_effect: float,
) -> float:
    """
    计算调整后的团队强度 TS_adj。
    
    方程参考: T1_8.tex Eq. 19
    
    LaTeX notation:
      TS_{adj,t} = TS_{raw,t} · C_{chem,t} · I_{inj,t}^{DRO} · E_{effect,t}
    
    符号定义:
      - TS_{adj,t}: 调整后的团队强度（adjusted team strength）
      - TS_{raw,t}: 原始团队强度（raw team strength），见 Eq. 15
      - C_{chem,t}: 化学系数（chemistry coefficient），见 Eq. 16
      - I_{inj,t}^{DRO}: 分布鲁棒伤害系数（robust injury coefficient），见 Eq. 17
      - E_{effect,t}: 教练和工作人员效果（coach & staff effect），见 Eq. 18
    
    参数:
      ts_raw: TS_{raw,t}，由 compute_team_strength_raw() 返回
      c_chem: C_{chem,t}，由 compute_chemistry_coefficient() 返回
      i_inj_dro: I_{inj,t}^{DRO}，由 compute_injury_coefficient_dro() 返回
      e_effect: E_{effect,t}，由 compute_coach_effect() 返回
      
    返回:
      TS_{adj,t}（无量纲，通常在 [0, 1] 范围内或由上层归一化）
    """
    return ts_raw * c_chem * i_inj_dro * e_effect
```

#### ❌ 禁止的做法

```python
# 错误示例 1：使用自创的简写或口语化表述
def compute_perf_score(O, I, P, D, R, A, B, weights):
    """
    计算球员强度。
    
    公式: perf = sum(attr * w for attr, w in zip([O,I,P,D,R,A,B], weights))
    
    参数:
      O, I, P, D, R, A, B: 属性值
      weights: 权重列表
    """
    # ❌ 无论文参考、无 LaTeX notation、公式简化
    return sum(attr * w for attr, w in zip([O, I, P, D, R, A, B], weights))

# 错误示例 2：变量别名与论文不符
def compute_adjusted_team_strength(raw_strength, chemistry, injury, coach):
    """
    计算调整团队强度。
    
    公式: adj_str = raw_strength * chemistry * injury * coach
    """
    # ❌ 变量名 adj_str 不对应 TS_{adj,t}，injury 含义模糊
    return raw_strength * chemistry * injury * coach

# 错误示例 3：方程编号错误或缺失
def compute_wins(ts_adj):
    """
    从团队强度推导赢场数。
    
    参数:
      ts_adj: 调整后的强度
    """
    # ❌ 无方程编号、无 LaTeX notation、无符号定义
    return 41 * ts_adj + 0.5  # 启发式估计

# 错误示例 4：属性混淆
def compute_injury_loss(roster, threshold):
    """
    计算伤害损失。
    """
    # ❌ I_{i,t} 是属性（injury attribute），不是损失；混淆了 Dur_{i,t}（durability）
    # 应该明确是 L_{inj,t}^ω（伤害损失驱动因子，Eq. 17）
    return sum(player.get_injury_loss() for player in roster)
```

#### 规约清单

- [ ] 每个包含数学的函数都有**论文章节和方程编号**（如 "T1_8.tex Section 3, Eq. 13"）
- [ ] 所有**符号和变量名**与论文一致（如 `PPS_{i,t}` 不能写成 `perf_score` 或 `player_strength`）
- [ ] 所有**LaTeX notation** 逐字引用论文，不做简化或个人改写
- [ ] 上标、下标、特殊符号（如 `^{DRO}`, `_{raw}`）完全保留
- [ ] 禁止使用**歧义的缩写**（如 `I` 既是进攻属性又是伤害系数，必须用 `I_{i,t}` 和 `I_{inj,t}^{DRO}` 明确区分）
- [ ] **符号定义**明确列出，避免下游使用者困惑

### 决策引擎工作流

- 月度时间步（Δt=1 月）。规划期限 H=120 月（2026–2036）
- 状态更新规则（方程 9–14）在每次决策后应用；不可跳过转换
- CVaR 预算参数（α=0.95, η=0.25）和竞争力下限（T₀=24, S^min=0.48）固定且不可协商

### 求解器兼容性

- 生成第一年行动计划（6 个决策模块：票价、商品/赞助、场地、收购、交易、合同）
- 报告基线对比（B1、B2、B3）和稳健性诊断（最坏情况 CVaR、λ_CVaR 影子价格）
- 实现可行性恢复以修复整数性和强制 CVaR 约束（方程 19–20）

### 代码多文件结构

**目标**：平衡模块清晰性与文件数量，避免单体臃肿与碎片过度。

**组织原则**：

1. **按论文章节+求解器阶段组织**

   以下结构可供参考

   ```
   src/
   ├── core/              # 核心数据结构（状态 S_t）
   │   ├── __init__.py
  │   ├── state.py       # 状态向量定义 (Eq. 4)
   │   └── types.py       # 通用类型、枚举
   ├── models/            # 性能和财务模型（Sections 3）
   │   ├── __init__.py
  │   ├── performance.py # PPS, TS_raw, 化学系数, 团队强度汇总 (Eq. 13-19)
  │   ├── finance.py     # 收益、成本、利润 (Eq. 20-29)
  │   └── dynamics.py    # 伤害、宏观、稳健性 (Eq. 5-12)
   ├── solver/            # 优化求解器（Section 5）
   │   ├── __init__.py
   │   ├── lagrangian.py  # Lagrangian 松弛与对偶分解
   │   ├── bundle.py      # Proximal Bundle 主问题
   │   ├── subproblems.py # 6 个决策模块的子问题
   │   └── feasibility.py # 可行性恢复
   ├── scenarios/         # 场景生成与 DRO（Section 4）
   │   ├── __init__.py
   │   ├── generator.py   # 场景生成器（模块化）
   │   └── ambiguity.py   # 模糊集定义与 moment 估计
   ├── engine/            # 决策引擎与月度滚动优化
   │   ├── __init__.py
   │   ├── rolling_horizon.py # 滚动优化主循环
   │   ├── inputs.py      # 表1 输入验证与加载
   │   └── output.py      # 年1行动计划输出格式化
   └── utils/             # 通用工具
       ├── __init__.py
       ├── logging.py     # 中文日志 + 追踪
       ├── io.py          # 数据 I/O（JSON, CSV）
       └── validation.py  # 验证函数
   ```
2. **单文件行数指标**

   - **目标**：200–500 行/文件（逻辑模块）
   - **超过 500 行**：考虑进一步拆分（如 `subproblems.py` → `subproblems_pricing.py`, `subproblems_roster.py` 等）
   - **少于 50 行**：检查是否过度碎片；考虑合并到相邻模块
   - **例外**：辅助类型文件（`types.py`, `constants.py`）可短于 50 行
3. **内聚性规则**

   - 同一文件中的所有类和函数应解决**同一个论文章节或算法阶段**的问题
   - 跨文件依赖应通过明确的导入链实现；禁止循环导入
   - `__init__.py` 中只暴露公共 API；内部类和函数保持私有
4. **MVP 阶段文件结构**
   MVP 阶段可以**延迟**高复杂性文件（如 `solver/lagrangian.py`, `scenarios/ambiguity.py`）的拆分，但须满足：

   - 文件内有明确的类和函数分隔注释
   - 每个未实现函数都有 `raise NotImplementedError(...)` + TODO
   - 将来迁移到独立文件时无需重构公共接口
5. **导入约定**

   ```python
   # src/models/performance.py
   from src.core.state import State
   from src.core.types import Player, TimeStep

   # src/solver/subproblems.py
   from src.models.performance import Performance
   from src.models.finance import Finance

   # 禁止反向导入：models 不导入 solver
   # 禁止兄弟导入：models.performance 不导入 models.finance
   # 应通过显式参数传递依赖
   ```
6. **文件命名与私有性**

   - 公共模块：`module_name.py` (如 `performance.py`)
   - 内部助手：`_helper.py` 或在公共文件中用 `_` 前缀
   - 测试文件：`tests/test_module_name.py` 与源文件结构对应

## 治理

### 实现前阅读清单（Pre-Implementation Reading Mandate）

**强制要求**：任何开发人员在开始实现任何功能（哪怕 MVP 阶段）前，必须完成以下阅读检查清单。未完成清单者禁止提交代码到 spec feature 分支。

#### 第一层：论文与设计理解

所有开发人员必须阅读并理解：

1. **原论文**（T1_8.tex）
   - [ ] 阅读 **摘要** (Abstract) - 理解整体目标和方法
   - [ ] 阅读 **导言** (Section 1) - 理解问题背景和解决方案框架
   - [ ] 阅读 **Section 2**（问题到模型映射）- 理解输出、要求和对应关系
   - [ ] 阅读 **Section 3**（状态定义和性能/财务模型）
    - [ ] 状态向量 S_t 的完整定义（Eq. 4）
    - [ ] 状态更新规则（Eq. 5-12）
    - [ ] PPS、团队强度、化学系数、伤害系数的所有方程（Eq. 13-19）
    - [ ] 收益、成本、利润的完整定义（Eq. 20-29）
   - [ ] 阅读 **Section 4**（场景生成与 DRO）- 理解模糊集和 moment 参数
   - [ ] 阅读 **Section 5**（优化模型 RH-SMIP）
    - [ ] 目标函数（Eq. 30）
     - [ ] 决策变量的 6 个模块定义
    - [ ] CVaR 约束（Eq. 32-33）
   - [ ] 阅读 **Algorithm**（Section 6）- 理解 Lagrangian 松弛 + Proximal Bundle 求解步骤
   - [ ] 阅读 **Appendix A（Table 1）**- 理解所有必需输入及其含义

2. **Feature Specification**（`specs/001-nyk-adms-model/spec.md`，若已生成）
   - [ ] 用户故事与优先级
   - [ ] 功能需求
   - [ ] 范围边界（MVP 阶段包含/不包含哪些模块）
   - [ ] 关键实体定义

3. **本宪法**（constitution.md）
   - [ ] 阅读所有 5 个核心原则（Principles I-V）
   - [ ] 阅读"论文验证与问题报告流程"
   - [ ] 理解"代码多文件结构"指导和内聚性规则
   - [ ] 理解"LaTeX Notation 规约"和注释规范
   - [ ] 阅读 MVP 接口声明策略和禁止的做法

#### 第二层：任务理解与依赖分析

选中某个任务前：

- [ ] **确认任务描述**：任务链接到哪个论文章节？对应哪些方程编号？
- [ ] **理解输入依赖**：此任务依赖的所有输入参数是否已在 Table 1 中定义？
- [ ] **理解输出依赖**：此任务的输出被哪些下游任务使用？
- [ ] **检查 BLOCKED 状态**：是否有关联的论文问题报告（docs/paper-issues/）？若有，任务被阻塞吗？
- [ ] **确认 MVP 范围**：此任务是否在 MVP 范围内？若否，是否有明确的 NotImplementedError 注释？

#### 第三层：符号与概念对齐

在实现任何函数前，确保你能回答：

- [ ] **符号定义**：此函数中使用的每个符号（如 `PPS_{i,t}`, `TS_{adj,t}`）的准确含义是什么？与论文定义一致吗？
- [ ] **量纲一致性**：输入和输出的量纲是什么？左右两边量纲匹配吗？
- [ ] **取值范围**：所有参数的合理取值范围是什么？是否有界？是否应归一化？
- [ ] **特殊情况**：有无边界条件、初值条件或循环定义需要明确？
- [ ] **交叉引用**：此函数涉及的所有方程编号都能找到吗？

#### 违反阅读清单的后果

- **代码审查拒绝**：任何 PR 若不能提供阅读清单的审核痕迹（如 PR 描述中明确列出阅读项），将被自动拒绝
- **任务阻塞**：未完成清单者的分配任务将被标记为"等待阅读完成"
- **再分配**：若检查发现实现中存在论文理解不足的证据（如变量名不一致、符号混淆等），任务将被收回并重新分配

#### 阅读完成证明

PR 提交时必须在 PR 描述中附加：

```markdown
## 阅读清单完成证明

### 第一层：论文与设计理解
- [x] 论文摘要和导言
- [x] Section 2：问题到模型映射
- [x] Section 3：状态和模型组件
  - [x] 状态向量 S_t (Eq. 4)
  - [x] PPS 和团队强度 (Eq. 13-19)
  - [x] 伤害系数和 DRO (Eq. 17)
- [x] Section 4：场景和 DRO
- [x] Section 5：优化模型
  - [x] 目标函数 (Eq. 30)
  - [x] CVaR 约束 (Eq. 32-33)
- [x] Algorithm：Lagrangian + Bundle
- [x] Appendix A：Table 1 所有输入

### 第二层：任务理解
- [x] 关联的论文章节：Section 3, Eq. 13-19
- [x] 输入依赖：已检查 Table 1 中 PPS 权重
- [x] 输出依赖：TS_raw 依赖此函数
- [x] BLOCKED 检查：无关联问题报告
- [x] MVP 范围确认：包含在 Phase 1

### 第三层：符号对齐
- [x] PPS_{i,t} 是球员 i 在月 t 的表现分（Eq. 13）
- [x] 量纲：标量，无量纲
- [x] 取值范围：由权重和属性确定（需 Table 1 参数）
- [x] 特殊情况：初始 PPS_{i,0} 由表 1 给出或从属性计算

关联问题报告（如有）：无
```

#### 例外情况

**不适用阅读清单的情况**：
- 纯工具性任务（如设置 CI/CD、文件夹结构）
- 依赖第三方库的 scaffolding（但仍需理解其整合点）

**缩减清单**：
- 若某个功能明确标记为 Phase 2+（MVP 中不实现），只需理解 API 接口和数据流向，无需深入学习该功能的所有方程细节

### PR 审查检查清单

所有 PR 必须验证：

- 无未解释的论文偏离（T1_8.tex）

- 测试通过三组不同输入场景
- 表1（必需输入）已满足或显式延迟（TODO）
- 第一年行动计划已生成且数值一致
- **语言政策**：文档用中文，代码注释用中文，变量名/函数名用英文，图表用英文
- **MVP 策略**：所有未实现函数有明确的 NotImplementedError + TODO，无启发式代替
- **代码结构**：单文件 200–500 行，内聚性清晰，无循环导入，MVP 阶段可延迟高复杂性拆分
- **LaTeX Notation**：所有数学注释严格按论文原文 notation，明确方程编号、符号定义，禁止缩写或简化
- **论文验证**：发现论文问题立刻停止，生成问题报告（见"论文验证与问题报告流程"），禁止启发式假设；所有 BLOCKED 任务有明确的问题报告链接
- **实现前阅读清单**：PR 必须附加阅读清单完成证明（见"实现前阅读清单"），包括论文章节、方程、任务理解、符号对齐等；缺少清单证明的 PR 自动拒绝

### 修订流程

修订本宪法需要：

- 与论文或 MCM 问题陈述关联的理由
- 表1 的更新（如引入新输入）
- 重新运行所有基线测试
- 更新 LAST_AMENDED_DATE 和版本号

**版本**: 1.5.0 | **制定日期**: 2026-02-01 | **最后修订**: 2026-02-01
