# Tasks: 媒体战略优化 (Media Strategy Optimization)

**输入**: 来自 `/specs/005-media-strategy-opt/` 的设计文档
**前提条件**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md)
**组织**: 任务按用户故事分组，以支持独立实施和测试。

## 格式说明: `[ID] [P?] [Story] 描述`

- **[P]**: 可并行执行（不同文件，无依赖项）
- **[Story]**: 该任务所属的用户故事（如 US1, US2, US3）
- 描述中包含确切的文件路径

---

## Phase 1: Setup (共享基础设施)

**目标**: 项目初始化与基础结构同步

- [X] T001 同步 `specs/005-media-strategy-opt/contracts/media_interface.py` 到项目结构中
- [X] T002 确保 `mcm` conda 环境处于激活状态并安装必要的依赖（numpy, pandas, matplotlib）

---

## Phase 2: Foundational (阻塞性前提任务)

**目标**: 在实施用户故事之前必须完成的核心基础设施

- [X] T003 在 `src/core/params.py` 中实现 `MediaParameters` 数据类（包含 ROI、成本系数和品牌提升系数）
- [X] T004 [P] 在 `src/core/params.py` 的 `ConfigurableParameters` 或 `InputParameters` 中集成 `MediaParameters`
- [X] T005 [P] 在 `src/core/types.py` 中验证并更新 `Decision` 类中 `r_stream` 和 `n_spon` 的约束范围

**检查点**: 基础架构就绪 - 用户故事实施现在可以并行开始

---

## Phase 3: User Story 1 - 优化媒体投资 (Priority: P1) ⭐ MVP

**目标**: 使模型能够内生地决定流媒体投资强度和赞助规模。

**独立测试**: 运行包含媒体变量的优化，验证输出决策中包含非零的媒体分配且 ROI 为正。

### Implementation for User Story 1

- [X] T006 [P] [US1] 在 `src/models/finance/revenue.py` 中实现 `compute_media_revenue` 函数
- [X] T007 [P] [US1] 在 `src/models/finance/cost.py` 中实现 `compute_media_cost` 函数
- [X] T008 [US1] 在 `src/models/finance/revenue.py` 的 `compute_total_revenue` 中集成媒体收入逻辑
- [X] T009 [US1] 在 `src/models/finance/cost.py` 的 `compute_total_cost` 中集成媒体成本逻辑
- [X] T010 [US1] 在 `src/models/dynamics/transition.py` 中修改 `fan_satisfaction` 更新逻辑，添加媒体平衡项（Media Lift）
- [X] T011 [US1] 运行 `scripts/main/run_engine.py` 验证媒体决策变量在基础场景下的行为

**检查点**: 用户故事 1 功能完整，媒体作为内生变量已参与决策。

---

## Phase 4: User Story 2 - 条件性策略转移 (Priority: P2)

**目标**: 演示模型在高风险或低饱和度下的“对冲”行为（转向媒体投资）。

**独立测试**: 对比高波动场景与低波动场景，验证高波动下媒体投资权重显著增加。

### Implementation for User Story 2

- [X] T012 [US2] 在 `src/engine/engine.py` 或 `src/solver/objective.py` 中确保 CVaR 权重正确影响媒体决策优化
- [X] T013 [US2] 运行敏感性分析，对比不同风险偏好（w_star）下的媒体投资比例
- [X] T014 [US2] 验证在 `fan_satisfaction` 较低时，流媒体投资是否如预期般增加以维持品牌价值

**检查点**: 策略转移逻辑已验证，模型展现了风险厌恶型的媒体对冲行为。

---

## Phase 5: User Story 3 - 任务 4 报告生成 (Priority: P3)

**目标**: 生成符合 T5.tex 要求的“一页纸媒体战略”报告和可视化图表。

**独立测试**: 运行报告脚本，检查 `outputs/reports/` 或 `outputs/plots/` 下是否生成媒体相关的分析图。

### Implementation for User Story 3

- [X] T015 [P] [US3] 在 `src/engine/report.py` 中添加媒体决策分析相关的可视化函数
- [X] T016 [US3] 创建 `scripts/analysis/analyze_media_strategy.py` 用于自动化生成任务 4 的策略总结报告
- [X] T017 [US3] 修改现有的汇总脚本（如 `run_shared.py`）以包含媒体分析模块输出

**检查点**: 任务 4 的最终交付物（报告和图表）可以通过脚本自动生成。

---

## Phase 6: Polish & Cross-Cutting Concerns

**目标**: 完善文档并检查系统性能。

- [X] T018 更新 `README.md` 和 `quickstart.md` 包含媒体策略的使用说明
- [X] T019 [P] 验证所有新添加代码的单元测试覆盖率（在 `tests/unit/` 下添加媒体模块测试）
- [X] T020 运行完整仿真流水线，确保每步运行时间符合 <5s 的性能要求

---

## 依赖关系与执行顺序

### 阶段依赖

- **Setup (Phase 1)**: 无依赖 - 可立即开始
- **Foundational (Phase 2)**: 依赖 Setup 完成 - 阻塞所有用户故事
- **User Stories (Phase 3+)**: 依赖 Foundational 阶段完成
  - 用户故事 1 (P1) 是核心 MVP，应优先完成
  - 用户故事 2 和 3 可以并在 P1 完成核心逻辑后进行
- **Polish (Final Phase)**: 依赖所有用户故事完成

### 并行机会

- T004, T005 可以并行
- T006, T007 可以并行
- 一旦 Phase 2 完成，US1 的核心实现可以开始
- US3 的可视化开发 (T015) 可以与 US2 的仿真验证 (T013) 并行执行

---

## 实施策略

### MVP 优先 (仅限用户故事 1)

1. 完成 Phase 1 & 2
2. 完成 Phase 3 (US1) - 核心公式与集成
3. **停止并验证**: 在基础脚本中看到非零且合理的 `r_stream` 输出

### 增量交付

1. 基础就绪 -> 决策变量激活
2. US1 -> 媒体 ROI 优化上线 (MVP)
3. US2 -> 风险/对冲行为验证
4. US3 -> 自动化分析报告导出
