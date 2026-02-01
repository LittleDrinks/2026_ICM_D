<!--
## SYNC IMPACT REPORT

**Version Change**: 1.1.0 → 1.2.0 (MINOR release - code multi-file structure guidance)

**Modified Sections**:
- "Implementation Standards" (AMENDED): Added "代码多文件结构" subsection

**Added Subsections**:
- "代码多文件结构" under "Implementation Standards" - Balanced file organization rules

**Templates Affected**:
- None (documentation remains single-file; guidance is for code organization only)

**Key Amendment Triggers for Future Updates**:
- Changes to paper (T1_8.tex) require Principle I updates
- New input categories beyond Table 1 require Principle III + IV amendments
- Solver algorithm changes require Solver Compliance section update

-->

# NYK-ADMS Decision Engine Constitution

<!-- The New York Knicks Automated Dynamic Management System -->

## Core Principles

### I. 论文完美复刻（1:1 保真度）

论文（T1_8.tex）中的每个模型组件、方程式和约束条件都**必须**不做简化地实现。所有数学符号、参数定义和算法步骤都是强制性的。偏离论文需要明确的理由和对本宪法的修订。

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
    """CVaR 约束评估（论文方程 19-20）"""
  
    def evaluate(self, decision_x: dict, scenario_omega: dict) -> float:
        """
        计算 CVaR 预算的剩余额度
      
        未在 MVP 中实现。
      
        TODO (Phase 2): 实现方程 19-20 的完整 CVaR 计算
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
   │   ├── state.py       # 状态向量定义 (Eq. 8)
   │   └── types.py       # 通用类型、枚举
   ├── models/            # 性能和财务模型（Sections 3）
   │   ├── __init__.py
   │   ├── performance.py # PPS, TS_raw, 化学系数, 团队强度汇总 (Eq. 3-7)
   │   ├── finance.py     # 收益、成本、利润 (Eq. 15-22)
   │   └── dynamics.py    # 伤害、宏观、稳健性 (Eq. 10-14)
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

### PR 审查检查清单

所有 PR 必须验证：

- 无未解释的论文偏离（T1_8.tex）
- 测试通过三组不同输入场景
- 表1（必需输入）已满足或显式延迟（TODO）
- 第一年行动计划已生成且数值一致
- **语言政策**：文档用中文，代码注释用中文，变量名/函数名用英文，图表用英文
- **MVP 策略**：所有未实现函数有明确的 NotImplementedError + TODO，无启发式代替
- **代码结构**：单文件 200–500 行，内聚性清晰，无循环导入，MVP 阶段可延迟高复杂性拆分

### 修订流程

修订本宪法需要：

- 与论文或 MCM 问题陈述关联的理由
- 表1 的更新（如引入新输入）
- 重新运行所有基线测试
- 更新 LAST_AMENDED_DATE 和版本号

**版本**: 1.2.0 | **制定日期**: 2026-02-01 | **最后修订**: 2026-02-01
