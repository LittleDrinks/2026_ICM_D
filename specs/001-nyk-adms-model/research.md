# Research: NYK-ADMS 修订计划的关键决策

**Feature Branch**: `001-nyk-adms-model`  
**Date**: 2026-02-01

---

## 决策 1：求解器采用 CVXPY + HiGHS，覆盖 QP/MIP

**Decision**: 使用 CVXPY 建模并调用 HiGHS 求解 QP/MIP 主问题与子问题。  
**Rationale**: 开源免费、与规格一致、具备 QP/MIP 能力，能实现论文规定的 Bundle 主问题与子问题求解。  
**Alternatives considered**: Gurobi/CPLEX（商业许可）、SCIP（生态与建模成本更高）。

---

## 决策 2：Proximal Bundle Method 按论文实现，不使用投影梯度近似

**Decision**: 真实构建 Bundle 主 QP、切割平面、对偶更新与收敛判据，不采用投影梯度近似。  
**Rationale**: 宪法要求 1:1 保真度，近似实现不满足算法步骤要求。  
**Alternatives considered**: 保留简化迭代（被否决，偏离论文）。

---

## 决策 3：CVaR 预算约束作为硬约束，输出 $\lambda_{\text{CVaR}}$

**Decision**: 将 CVaR 预算约束按论文方程执行为硬约束，并在输出中提供 $\lambda_{\text{CVaR}}$ 与激活率。  
**Rationale**: 论文将 CVaR 作为预算约束而非仅目标项；输出影子价格是必需诊断项。  
**Alternatives considered**: 将 CVaR 仅作为目标项或事后评估（被否决）。

---

## 决策 4：DRO 模糊集与最坏期望接入求解流程

**Decision**: 使用矩基模糊集构造最坏情形期望，作为求解器内层问题的一部分。  
**Rationale**: 论文核心贡献是 DRO；名义场景仿真不足以满足稳健性要求。  
**Alternatives considered**: 仅保留场景采样（被否决，偏离论文）。

---

## 决策 5：公式-代码映射表进入“待核验”状态并重建

**Decision**: 将映射表状态统一置为“待核验/需整改”，以审计为准逐条恢复。  
**Rationale**: 当前映射表与实现不一致，需在修订中重新核验行号与状态。  
**Alternatives considered**: 保持现状（被否决，误导审计）。

---

## 决策 6：输出数据结构补齐风险诊断字段

**Decision**: 在求解结果与年度计划中新增 CVaR 激活率、$\lambda_{\text{CVaR}}$、预算裕度等字段。  
**Rationale**: 满足用户故事与宪法的“可解释输出语义”。  
**Alternatives considered**: 仅输出利润与胜场（被否决）。