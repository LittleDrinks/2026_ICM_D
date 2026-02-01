# Implementation Plan: NYK-ADMS 决策引擎 1:1 完美实现（修订）

**Branch**: `001-nyk-adms-model` | **Date**: 2026-02-01 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `specs/001-nyk-adms-model/spec.md`

## Summary

本修订计划用于将当前实现从近似/占位符状态收敛到论文 1:1 复刻。重点包括：启用 CVXPY + HiGHS 求解 QP/MIP 主问题；补齐 Lagrangian 松弛 + Proximal Bundle 主问题与子问题分解；将 CVaR 预算约束作为硬约束并输出 $\lambda_{\text{CVaR}}$ 与激活率；将 DRO 模糊集与最坏期望接入求解；同步更新公式映射与输出格式，确保可追溯性与一致性。

## Technical Context

**Language/Version**: Python 3.10  
**Primary Dependencies**: NumPy, SciPy, Pandas, PyYAML, CVXPY, HiGHS, pytest  
**Storage**: YAML/CSV 文件  
**Testing**: pytest（单元 + 集成）  
**Target Platform**: Windows/Linux/macOS  
**Project Type**: 单项目 Python 包结构  
**Performance Goals**: 单次月度优化 < 1 小时  
**Constraints**: 内存 < 8GB；默认 |$\Omega$|=100；禁止启发式代替论文算法  
**Scale/Scope**: 120 个月滚动优化，14–15 人阵容  

## Constitution Check

| 宪法原则 | 状态 | 备注 |
|----------|------|------|
| I. 论文完美复刻（1:1 保真度） | ✅ 通过（修订目标） | 本计划要求移除所有近似实现 |
| II. 测试驱动再现 | ✅ 通过（修订目标） | 增补约束/算法测试 |
| III. 完整输入规范（表1驱动） | ✅ 通过 | 保持现有输入校验 |
| IV. 环境与再现栈 | ✅ 通过 | environment.yml/pyproject 已固定 |
| V. 可解释输出语义 | ✅ 通过（修订目标） | 输出 $\lambda_{\text{CVaR}}$ 与激活率 |

## Project Structure

### Documentation (this feature)

```text
specs/001-nyk-adms-model/
├── plan.md              # 本文件（修订计划）
├── research.md          # Phase 0 输出：研究与决策
├── data-model.md        # Phase 1 输出：数据模型设计
├── quickstart.md        # Phase 1 输出：快速启动指南
├── contracts/           # Phase 1 输出：API/公式契约
│   └── formula-mapping.md
└── tasks.md             # Phase 2 输出：任务分解
```

### Source Code (repository root)

```text
src/
├── baselines/
├── core/
├── data/
├── engine/
├── models/
├── scenarios/
├── solver/
└── utils/

tests/
├── integration/
└── unit/
```

**Structure Decision**: 采用单项目 Python 包结构，与当前仓库布局一致。

## Complexity Tracking

无。

## Phase 0 Research Outcomes

- 见 [research.md](research.md)

## Phase 1 Design Outputs

- 数据模型：[data-model.md](data-model.md)
- 公式映射：[contracts/formula-mapping.md](contracts/formula-mapping.md)
- 快速启动：[quickstart.md](quickstart.md)