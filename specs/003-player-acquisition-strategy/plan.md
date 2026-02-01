# Implementation Plan: Player Acquisition Strategy

**Branch**: `003-player-acquisition-strategy` | **Date**: 2026-02-01 | **Spec**: specs/003-player-acquisition-strategy/spec.md
**Input**: Feature specification from `/specs/003-player-acquisition-strategy/spec.md`

**Note**: This template is filled in by the `/speckit.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

实现球员获取策略的决策引擎与 HTML 报告：基于现有 RH-SMIP 模型输出 y_star/n_st/y_ext 等决策变量，使用 mock CSV 输入，产出 JSON 与静态 HTML 报告；同时扩展 formula-mapping 变量链路与验证脚本的落地入口。

## Technical Context

<!--
  ACTION REQUIRED: Replace the content in this section with the technical details
  for the project. The structure here is presented in advisory capacity to guide
  the iteration process.
-->

**Language/Version**: Python 3.10
**Primary Dependencies**: numpy, scipy, pandas, pyyaml, cvxpy, highspy
**Storage**: CSV/JSON 文件
**Testing**: pytest
**Target Platform**: 本地命令行（Windows/跨平台）
**Project Type**: single
**Performance Goals**: 30 秒内生成决策 JSON 与 HTML 报告（SC-001）
**Constraints**: 1:1 复刻论文公式；无启发式替代；中文输出与注释
**Scale/Scope**: 10-15 人阵容输入，单队单赛季决策

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- 论文 1:1 复刻与 LaTeX 标注规范：保持一致，不引入简化或启发式。通过。
- TDD 与基线对比要求：计划保留测试与基线对比输出。通过。
- 输入规范（Table 1）：仅使用显式 CSV 输入；缺失项需报错。通过。
- 语言政策：文档与注释中文优先，变量名英文。通过。
- MVP 未实现策略：若有延后模块，必须 NotImplementedError + TODO。通过。

## Project Structure

### Documentation (this feature)

```text
specs/[###-feature]/
├── plan.md              # This file (/speckit.plan command output)
├── research.md          # Phase 0 output (/speckit.plan command)
├── data-model.md        # Phase 1 output (/speckit.plan command)
├── quickstart.md        # Phase 1 output (/speckit.plan command)
├── contracts/           # Phase 1 output (/speckit.plan command)
└── tasks.md             # Phase 2 output (/speckit.tasks command - NOT created by /speckit.plan)
```

### Source Code (repository root)

<!--
  ACTION REQUIRED: Replace the placeholder tree below with the concrete layout
  for this feature. Delete unused options and expand the chosen structure with
  real paths (e.g., apps/admin, packages/something). The delivered plan must
  not include Option labels.
-->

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

**Structure Decision**: 单项目结构，复用现有 src/ 与 tests/ 目录。

* [ ] Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation                  | Why Needed         | Simpler Alternative Rejected Because |
| -------------------------- | ------------------ | ------------------------------------ |
| [e.g., 4th project]        | [current need]     | [why 3 projects insufficient]        |
| [e.g., Repository pattern] | [specific problem] | [why direct DB access insufficient]  |
