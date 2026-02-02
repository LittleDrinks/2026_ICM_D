# 实施计划：媒体战略优化

**分支**: `005-media-strategy-opt` | **日期**: 2026-02-02 | **规范**: [spec.md](spec.md)
**输入**: 来自 `/specs/005-media-strategy-opt/spec.md` 的功能规范

## 摘要

通过内生化流媒体投资和赞助决策来实现任务 4 的媒体战略优化。该解决方案将修改收入、成本和状态转移模型以包含媒体变量，允许决策引擎在短期媒体成本与长期品牌稳定性和收入多样化之间进行权衡。

## 技术背景

**语言/版本**: Python 3.10+
**主要依赖**: numpy, pandas, scipy
**存储**: N/A (内存中仿真状态)
**测试**: pytest
**目标平台**: Windows/Linux (本地执行)
**项目类型**: 仿真/优化引擎
**性能目标**: 每个优化步骤 <5s (保持现有性能)。
**约束**: 必须严格遵循 T4.tex 对变量行为的描述。
**规模/范围**: 扩展现有的财务/动力学模块；新的报告脚本。

## 宪法检查

*关卡: 必须在 Phase 0 研究之前通过。Phase 1 设计后重新检查。*

- [x] **原则 I (1:1 保真度)**: 实现 T4 扩展而不违反 T1 方程。
- [x] **原则 II (TDD)**: 在规范中定义了测试。
- [x] **原则 III (输入规范)**: 新输入 (`MediaParams`) 将是明确的。
- [x] **原则 IV (环境)**: 使用 `mcm` conda 环境。
- [x] **原则 V (可解释性)**: 输出包含可读的战略报告。

## 项目结构

### 文档

```text
specs/005-media-strategy-opt/
├── plan.md              # 本文件
├── research.md          # Phase 0: 研究发现
├── data-model.md        # Phase 1: 实体定义
├── quickstart.md        # Phase 1: 使用指南
├── contracts/           # Phase 1: API/接口定义
└── tasks.md             # Phase 2: 实施任务
```

### 源代码

```text
src/
├── core/
│   ├── params.py        # 添加 MediaConfig/Params
│   └── types.py         # 验证决策变量范围
├── models/
│   ├── finance/
│   │   ├── revenue.py   # 添加 compute_media_revenue
│   │   └── cost.py      # 添加 compute_media_cost
│   └── dynamics/
│       └── market.py    # 更新 FanBase 动力学以包含媒体影响
└── engine/
    └── report.py        # 添加任务 4 特定的报告
```

## 复杂度跟踪

| 违规项 | 为何需要 | 拒绝更简单替代方案的原因 |
|-----------|------------|-------------------------------------|
| 无 | | |
