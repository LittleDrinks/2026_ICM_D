# Implementation Plan: 公式实现对齐修复

**Branch**: `002-formula-alignment-fix` | **Date**: 2026-02-01 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/002-formula-alignment-fix/spec.md`

**Note**: This template is filled in by the `/speckit.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

修复代码审计发现的 12 个核心问题，包括 Eq.22-25 收入链路断裂、PPS 权重硬编码、DRO 模糊集未接入、CVaR 约束未集成、阵容转移规则未实现等。采用分阶段修复策略：
1. **Phase A (P0/P1)**: 修复链路断裂问题（收入链路、目标函数、CVaR、DRO、竞争力）
2. **Phase B (P2)**: 参数化修复（球员属性、expected_minutes、FCF）
3. **Phase C (P2)**: 阵容动态修复（RosterTransition、续约逻辑）
4. **Phase D (P3)**: 求解算法完善（Bundle Method 可行性恢复）
5. **Phase E (P3)**: 抽象函数参数化接口

## Technical Context

**Language/Version**: Python 3.10 (conda `mcm` 环境)  
**Primary Dependencies**: numpy>=1.24, scipy>=1.10, pandas>=2.0, cvxpy>=1.4, highspy>=1.5  
**Storage**: CSV 文件 (data/)、YAML 配置 (src/data/config/)  
**Testing**: pytest>=7.0 (tests/unit/, tests/integration/)  
**Target Platform**: Windows/Linux 本地开发 + 服务器执行  
**Project Type**: single (命令行决策引擎)  
**Performance Goals**: 12 月规划期在 <10 秒内完成优化求解  
**Constraints**: 严格遵循论文公式（Constitution Principle I），内存 <2GB  
**Scale/Scope**: 单队阵容 15 人，120 月规划窗口，6 个决策模块

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### Principle I: 论文完美复刻（1:1 保真度）

| 检查项 | 状态 | 说明 |
|--------|------|------|
| 所有修复严格对齐 T1_8.tex 方程 | ✅ PASS | 修复 Eq.3, 13-17, 19-33 链路问题 |
| 代码注释使用 LaTeX notation | ✅ PASS | 将更新所有修复函数的 LaTeX 注释 |
| 禁止启发式替代公式 | ✅ PASS | 移除硬编码值，恢复完整计算链路 |
| 论文问题需生成问题报告 | ⚠️ WATCH | 若发现公式问题，生成 docs/paper-issues/ 报告 |

### Principle II: 测试驱动再现

| 检查项 | 状态 | 说明 |
|--------|------|------|
| 单元测试覆盖每个修复 | ✅ PLAN | SC-001 至 SC-010 定义在 spec.md |
| 集成测试验证端到端 | ✅ PLAN | tests/integration/ 已有框架 |
| 基线对比 (B1, B2, B3) | ✅ EXIST | src/baselines/ 已实现 |
| MVP 接口声明策略 | ✅ PASS | 现有占位实现将升级为完整实现 |

### Principle III: 完整输入规范（表1 驱动）

| 检查项 | 状态 | 说明 |
|--------|------|------|
| 球员 7 属性来自输入 | ⚠️ FIX | 当前硬编码，需从 Table 1 加载或使用回退逻辑 |
| expected_minutes 输入 | ⚠️ FIX | 当前使用薪资启发式，需增加输入字段 |
| 模糊集参数输入 | ✅ EXIST | ambiguity.py 已定义参数结构 |

### Principle IV: 环境与再现栈

| 检查项 | 状态 | 说明 |
|--------|------|------|
| conda mcm 环境 | ✅ PASS | environment.yml 已固定 |
| 月度滚动优化 | ✅ EXIST | engine.py 已实现 Δt=1 月 |
| 状态更新方程 8-14 | ⚠️ FIX | dynamics.py 续约逻辑断裂 |

### Principle V: 可解释输出语义

| 检查项 | 状态 | 说明 |
|--------|------|------|
| 决策变量可解释 | ✅ EXIST | output.py 已定义 |
| CVaR 诊断输出 | ⚠️ FIX | 约束未接入，无法输出 λ_CVaR |
| 年1行动计划 | ✅ EXIST | 6 个模块决策已定义 |

### 门禁结论 (Pre-Phase 0)

- **总体状态**: ✅ PASS with fixes
- **待修复项**: 4 个 ⚠️ FIX 项在 spec.md 功能需求中已覆盖
- **无阻塞违规**: 所有问题属于"实现不完整"而非"论文冲突"

### Post-Phase 1 Re-evaluation

| Principle | Pre-Design | Post-Design | Notes |
|-----------|------------|-------------|-------|
| I. 论文复刻 | ✅ PASS | ✅ PASS | 所有 API 契约对齐论文方程 |
| II. 测试驱动 | ✅ PLAN | ✅ PLAN | quickstart.md 定义了验证步骤 |
| III. 完整输入 | ⚠️ FIX | ✅ DESIGN | data-model.md 定义了扩展字段 |
| IV. 环境再现 | ⚠️ FIX | ✅ DESIGN | roster_transition 契约已定义 |
| V. 可解释输出 | ⚠️ FIX | ✅ DESIGN | dro-interface 契约包含诊断输出 |

**结论**: 所有门禁通过，设计符合 Constitution 要求。

## Project Structure

### Documentation (this feature)

```text
specs/002-formula-alignment-fix/
├── plan.md              # This file (/speckit.plan command output)
├── research.md          # Phase 0 output - 技术研究结论
├── data-model.md        # Phase 1 output - 扩展实体定义
├── quickstart.md        # Phase 1 output - 快速验证指南
├── contracts/           # Phase 1 output - API 契约文档
│   ├── revenue-chain.md   # 收入链路 API
│   ├── roster-transition.md # 阵容转移 API
│   └── dro-interface.md   # DRO 接口 API
└── tasks.md             # Phase 2 output (/speckit.tasks command - NOT created by /speckit.plan)
```

### Source Code (repository root)

```text
src/
├── core/
│   ├── state.py         # PlayerState 扩展 (新增 7 属性 + expected_minutes)
│   ├── types.py         # ContractDecision 扩展 (新增 extension_targets)
│   └── params.py        # 参数配置
├── models/
│   ├── performance.py   # PPS 修复 (FR-B01, FR-B02)
│   ├── finance.py       # 收入链路修复 (FR-A01, FR-A02)
│   ├── dynamics.py      # 续约逻辑修复 (阵容转移调用)
│   └── functions.py     # 抽象函数接口 (FR-E01, FR-E02)
├── solver/
│   ├── objective.py     # 目标函数修复 (FR-A03, FR-A04)
│   ├── constraints.py   # CVaR 接入 + 竞争力链路 (FR-A05, FR-A06, FR-A08)
│   ├── bundle.py        # 可行性恢复调用 (FR-D01, FR-D02)
│   └── cvxpy_solver.py  # CVXPY 求解器 CVaR 集成
├── engine/
│   ├── engine.py        # DRO 模糊集创建与传递 (FR-A07)
│   └── inputs.py        # 输入验证扩展
├── scenarios/
│   └── ambiguity.py     # MomentAmbiguitySet (已存在)
└── utils/
    └── roster_transition.py  # 新增: RosterTransition 类 (FR-C01 ~ FR-C06)

tests/
├── unit/
│   ├── test_finance.py      # 收入链路测试
│   ├── test_performance.py  # PPS 属性测试
│   ├── test_constraints.py  # CVaR 约束测试
│   └── test_dynamics.py     # 续约逻辑测试
└── integration/
    ├── test_engine.py       # DRO 端到端测试
    └── test_baselines.py    # 基线对比测试
```

**Structure Decision**: 沿用现有 single project 结构，新增 `roster_transition.py` 封装阵容变更逻辑，遵循 Constitution 的 200-500 行/文件指标。

## Complexity Tracking

> **无阻塞性违规**：所有修复均为"恢复论文完整实现"，不引入额外复杂性。

| 修改 | 原因 | 为何不选择更简单方案 |
|------|------|---------------------|
| 新增 RosterTransition 类 | 封装阵容变更逻辑 (引援/交易/续约) | 直接在 dynamics.py 实现会超过 500 行阈值 |
| PlayerState 扩展 7 属性 | Table 1 要求的完整输入 | 使用推断值违反 Principle III |
| 增加可配置函数接口 | 抽象函数 $f_{gate}$ 等可替换 | 硬编码违反论文可扩展性意图 |
