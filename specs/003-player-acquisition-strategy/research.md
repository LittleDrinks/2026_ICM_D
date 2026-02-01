# 研究结论 (Phase 0)

## 结论 1: 求解器实现采用 CVXPY + HiGHS 的严格线性/凸建模

- Decision: 使用 CVXPY 表达优化模型，默认求解器为 HiGHS（cp.HIGHS），并通过 Parameter 复用模型以支持多场景/多期滚动计算。
- Rationale: 与现有依赖一致（cvxpy/highspy 已在环境中），支持 LP/QP/MIP；通过参数化可显著减少重复建模成本。
- Alternatives considered: 
  - 直接调用 commercial solver（Gurobi/CPLEX）：许可证与环境不稳定
  - 自研启发式：违反 1:1 论文复刻原则

## 结论 2: 报告生成采用标准库模板 + pandas 表格 + 内联 SVG 图表

- Decision: 使用标准库 `string.Template` 拼接 HTML，表格用 pandas `DataFrame.to_html()` 生成，图表用内联 SVG 渲染折线/柱状，避免新增依赖。
- Rationale: 不引入新包，符合可复现与轻依赖要求；生成静态 HTML 易于验收与归档。
- Alternatives considered:
  - Jinja2 模板：更灵活但需新增依赖
  - Plotly/Matplotlib：图表更丰富但增加依赖与渲染成本
